"""
GPU Worker Runtime — Execution plane for remote GPU Worker Agents.

This service runs on cloud GPU VMs and:
  1. Polls the control plane for available jobs via /api/v1/worker-jobs/claim
  2. Downloads job payload and assets
  3. Executes rendering (TTS + Face2Face synthesis)
  4. Uploads output and reports completion

Configuration is entirely via environment variables.
"""

import os
import sys
import json
import time
import uuid
import hashlib
import logging
import traceback
from datetime import datetime, timezone

import httpx

import boto3

# ─── Configuration ────────────────────────────────────────────────────────────

CONTROL_PLANE_URL = os.environ.get("CONTROL_PLANE_URL", "http://localhost:8000")
WORKER_ID = os.environ.get("WORKER_ID", f"worker-{uuid.uuid4().hex[:8]}")
WORKER_SHARED_SECRET = os.environ.get("WORKER_SHARED_SECRET", "change-me-worker")
WORKER_CAPABILITIES = os.environ.get("WORKER_CAPABILITIES", "synthesis").split(",")
WORKER_MAX_VRAM = int(os.environ.get("WORKER_MAX_VRAM", "24"))
WORKER_GPUS_JSON = os.environ.get("WORKER_GPUS_JSON", "")
POLL_INTERVAL_SECONDS = int(os.environ.get("POLL_INTERVAL_SECONDS", "5"))
DRY_RUN = os.environ.get("DRY_RUN", "false").lower() in ("true", "1", "yes")
LOG_LEVEL = os.environ.get("LOG_LEVEL", "INFO").upper()

# S3 Configuration
S3_ENDPOINT_URL = os.environ.get("S3_ENDPOINT_URL", "http://minio:9000")
S3_ACCESS_KEY = os.environ.get("S3_ACCESS_KEY", "minioadmin")
S3_SECRET_KEY = os.environ.get("S3_SECRET_KEY", "minioadmin")
S3_BUCKET_NAME = os.environ.get("S3_BUCKET_NAME", "vision-avatar-storage")

# ─── Logging ──────────────────────────────────────────────────────────────────

logging.basicConfig(
    level=getattr(logging, LOG_LEVEL, logging.INFO),
    format="%(asctime)s | %(levelname)-7s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    stream=sys.stdout,
)
log = logging.getLogger("worker-runtime")


def _api(path: str) -> str:
    """Build full API URL for jobs."""
    return f"{CONTROL_PLANE_URL}/api/v1/worker-jobs{path}"


def _worker_api(path: str) -> str:
    """Build full API URL for worker management."""
    return f"{CONTROL_PLANE_URL}/api/v1/workers{path}"


def check_termination(client: httpx.Client) -> bool:
    """Check if control plane has requested termination for this worker."""
    try:
        resp = client.get(
            _worker_api(f"/termination-status?worker_id={WORKER_ID}"),
            headers=_headers(),
            timeout=5
        )
        if resp.status_code == 200:
            data = resp.json()
            if data.get("termination_requested"):
                log.warning(f"TERMINATION REQUESTED: {data.get('termination_reason')} - exiting gracefully")
                return True
    except Exception as e:
        log.error(f"Failed to check termination status: {e}")
    return False


def _headers() -> dict:
    """Auth headers for control-plane requests."""
    return {
        "X-Worker-Token": WORKER_SHARED_SECRET,
        "Content-Type": "application/json",
    }


def _build_gpus() -> list:
    """Parse WORKER_GPUS_JSON or build a single-GPU list from WORKER_MAX_VRAM."""
    if WORKER_GPUS_JSON:
        try:
            return json.loads(WORKER_GPUS_JSON)
        except json.JSONDecodeError:
            log.warning("Invalid WORKER_GPUS_JSON — falling back to max_vram")
    return [{"id": 0, "vram": WORKER_MAX_VRAM, "status": "idle"}]


# ─── Control-Plane Communication ─────────────────────────────────────────────

def claim_job(client: httpx.Client) -> dict | None:
    """Attempt to claim a job from the control plane."""
    body = {
        "worker_id": WORKER_ID,
        "max_vram": WORKER_MAX_VRAM,
        "capabilities": WORKER_CAPABILITIES,
        "gpus": _build_gpus(),
    }
    try:
        resp = client.post(_api("/claim"), json=body, headers=_headers(), timeout=10)
        if resp.status_code == 404:
            return None  # No pending jobs
        if resp.status_code == 409:
            log.warning(f"Claim conflict: {resp.json().get('detail', 'unknown')}")
            return None
        resp.raise_for_status()
        return resp.json()
    except httpx.HTTPStatusError as e:
        log.error(f"Claim HTTP error: {e.response.status_code} {e.response.text[:200]}")
        return None
    except httpx.RequestError as e:
        log.error(f"Claim network error: {e}")
        return None


def report_progress(client: httpx.Client, job_id: str, message: str):
    """Send a heartbeat / progress update."""
    try:
        resp = client.post(
            _api("/progress"),
            json={"job_id": job_id, "status": "running", "message": message},
            headers=_headers(),
            timeout=10,
        )
        resp.raise_for_status()
    except Exception as e:
        log.warning(f"Progress report failed: {e}")


def report_complete(client: httpx.Client, job_id: str, status: str,
                    result_url: str | None = None, error_message: str | None = None):
    """Report job completion or failure."""
    body = {"job_id": job_id, "status": status}
    if result_url:
        body["result_url"] = result_url
    if error_message:
        body["error_message"] = error_message[:2000]  # Truncate long traces
    try:
        resp = client.post(_api("/complete"), json=body, headers=_headers(), timeout=10)
        resp.raise_for_status()
        log.info(f"Job {job_id} reported as {status}")
    except Exception as e:
        log.error(f"Failed to report completion for {job_id}: {e}")


def fetch_payload(client: httpx.Client, job_id: str) -> dict | None:
    """Fetch the full job payload from the control plane."""
    try:
        resp = client.get(_api(f"/{job_id}/payload"), headers=_headers(), timeout=10)
        resp.raise_for_status()
        return resp.json()
    except Exception as e:
        log.error(f"Failed to fetch payload for {job_id}: {e}")
        return None


# ─── Job Execution ────────────────────────────────────────────────────────────

def execute_dry_run(client: httpx.Client, job: dict, payload: dict):
    """
    Dry-run execution: claim → progress → fake complete.
    Validates end-to-end communication without GPU.
    """
    job_id = job["job_id"]
    log.info(f"[DRY-RUN] Executing job={job_id} video={job['video_id']}")

    report_progress(client, job_id, "DRY-RUN: Starting fake execution")
    time.sleep(1)
    report_progress(client, job_id, "DRY-RUN: Processing...")
    time.sleep(1)

    fake_url = f"https://storage.example.com/dry-run/{uuid.uuid4().hex[:12]}.mp4"
    report_complete(client, job_id, "completed", result_url=fake_url)
    log.info(f"[DRY-RUN] Job {job_id} completed with fake URL: {fake_url}")


def execute_real(client: httpx.Client, job: dict, payload: dict):
    """
    Real execution simulation (Remote Mock).
    Generates a dummy file, uploads to S3, reports completion.
    """
    job_id = job["job_id"]
    log.info(f"[RENDER] Executing job={job_id} video={job['video_id']}")

    report_progress(client, job_id, "Rendering (Simulated)...")
    time.sleep(2) # Simulate work

    # 1. Create dummy output
    filename = f"{job_id}_output.mp4"
    with open(filename, "wb") as f:
        f.write(b"fake_video_content_from_remote_worker")
    
    # 2. Upload to S3
    try:
        report_progress(client, job_id, "Uploading result...")
        
        s3 = boto3.client(
            "s3",
            endpoint_url=S3_ENDPOINT_URL,
            aws_access_key_id=S3_ACCESS_KEY,
            aws_secret_access_key=S3_SECRET_KEY
        )
        
        key = f"users/{payload.get('owner_id', 'unknown')}/videos/{filename}"
        s3.upload_file(filename, S3_BUCKET_NAME, key)
        log.info(f"Uploaded to S3: {S3_BUCKET_NAME}/{key}")
        
        # 3. Report Success with KEY
        report_complete(client, job_id, "completed", result_url=key)
        
    except Exception as e:
        log.error(f"S3 Upload failed: {e}")
        report_complete(client, job_id, "failed", error_message=f"S3 Upload Failed: {e}")
    finally:
        if os.path.exists(filename):
            os.remove(filename)


# ─── Main Loop ────────────────────────────────────────────────────────────────

def main():
    """Main worker loop: poll → claim → execute → report."""
    log.info("=" * 60)
    log.info("  GPU Worker Runtime Starting")
    log.info("=" * 60)
    log.info(f"  Worker ID:       {WORKER_ID}")
    log.info(f"  Control Plane:   {CONTROL_PLANE_URL}")
    log.info(f"  Capabilities:    {WORKER_CAPABILITIES}")
    log.info(f"  Max VRAM:        {WORKER_MAX_VRAM} GB")
    log.info(f"  GPUs:            {_build_gpus()}")
    log.info(f"  Poll Interval:   {POLL_INTERVAL_SECONDS}s")
    log.info(f"  Dry Run:         {DRY_RUN}")
    log.info("=" * 60)

    with httpx.Client() as client:
        consecutive_empty = 0

        while True:
            try:
                # 0. Check for termination request
                if check_termination(client):
                    log.info("Self-terminating as requested by control plane.")
                    return

                # 1. Claim a job
                job = claim_job(client)

                if job is None:
                    consecutive_empty += 1
                    if consecutive_empty <= 3 or consecutive_empty % 30 == 0:
                        log.info(f"No pending jobs (poll #{consecutive_empty})")
                    time.sleep(POLL_INTERVAL_SECONDS)
                    continue

                consecutive_empty = 0
                job_id = job["job_id"]
                log.info(f"Claimed job={job_id} video={job['video_id']} gpu={job['assigned_gpu_id']}")

                # 2. Fetch payload
                report_progress(client, job_id, "Fetching job payload...")
                payload = fetch_payload(client, job_id)

                if not payload:
                    report_complete(client, job_id, "failed",
                                    error_message="Failed to fetch job payload")
                    continue

                # 3. Execute
                try:
                    if DRY_RUN:
                        execute_dry_run(client, job, payload)
                    else:
                        execute_real(client, job, payload)
                except Exception as e:
                    error_msg = f"{type(e).__name__}: {str(e)}\n{traceback.format_exc()[-500:]}"
                    log.error(f"Execution failed for job={job_id}: {e}")
                    report_complete(client, job_id, "failed", error_message=error_msg)

            except KeyboardInterrupt:
                log.info("Shutting down worker runtime...")
                break
            except Exception as e:
                log.error(f"Unexpected error in main loop: {e}")
                time.sleep(POLL_INTERVAL_SECONDS)


if __name__ == "__main__":
    main()
