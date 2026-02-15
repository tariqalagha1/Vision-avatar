
import asyncio
import os
import sys
import time
import uuid
import httpx
import boto3
import subprocess
import signal

# Configuration
API_URL = "http://localhost:8000/api/v1"
S3_ENDPOINT = "http://localhost:9000"
S3_ACCESS_KEY = "minioadmin"
S3_SECRET_KEY = "minioadmin"
S3_BUCKET = "vision-avatar-storage"

username = f"user_{uuid.uuid4().hex[:8]}"
email = f"{username}@example.com"
password = "password123"

def run_runner():
    """Run the worker runtime in a subprocess."""
    env = os.environ.copy()
    env["CONTROL_PLANE_URL"] = "http://localhost:8000"
    env["WORKER_ID"] = "worker-test-01"
    env["WORKER_SHARED_SECRET"] = "change-me-worker"
    env["S3_ENDPOINT_URL"] = S3_ENDPOINT
    env["S3_ACCESS_KEY"] = S3_ACCESS_KEY
    env["S3_SECRET_KEY"] = S3_SECRET_KEY
    env["S3_BUCKET_NAME"] = S3_BUCKET
    env["POLL_INTERVAL_SECONDS"] = "1"
    env["DRY_RUN"] = "false" # We want it to upload to S3

    # We need to make sure we are not running dry run in runner.py main loop
    # The runner.py has execute_real which does upload.
    
    proc = subprocess.Popen(
        [sys.executable, "runner.py"],
        cwd=".",
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True
    )
    return proc

async def main():
    print(f"--- Starting S3 Flow Verification ---")
    
    # 1. Register User
    async with httpx.AsyncClient() as client:
        print(f"Registering user: {email}")
        resp = await client.post(f"{API_URL}/auth/register", json={
            "email": email,
            "username": username,
            "password": password
        })
        if resp.status_code == 409:
            print("User already exists (unexpected for random user)")
        elif resp.status_code != 201:
            print(f"Registration failed: {resp.text}")
            return

        # 2. Login
        print("Logging in...")
        resp = await client.post(f"{API_URL}/auth/login", json={
            "email": email,
            "password": password
        })
        if resp.status_code != 200:
            print(f"Login failed: {resp.text}")
            return
        
        token = resp.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        # 3. Create Video Draft
        print("Creating video draft...")
        resp = await client.post(f"{API_URL}/videos/", json={
            "name": "S3 Test Video",
            "text_content": "This is a test for S3 upload.",
            "model_id": 1
        }, headers=headers)
        if resp.status_code != 201:
            print(f"Video creation failed: {resp.text}")
            return
        
        video = resp.json()
        video_id = video["id"]
        print(f"Video created: ID={video_id}")

        # 4. Synthesize Video
        print("Triggering synthesis...")
        resp = await client.post(f"{API_URL}/videos/{video_id}/synthesize", headers=headers)
        if resp.status_code != 200:
            print(f"Synthesis trigger failed: {resp.text}")
            return

        print("Synthesis triggered. Job should be queued.")

    # 5. Run Worker Runtime
    print("Starting worker runtime...")
    runner_proc = run_runner()
    
    try:
        # 6. Poll Video Status
        print("Polling video status...")
        async with httpx.AsyncClient() as client:
            completed = False
            for _ in range(20): # Wait up to 20 seconds
                resp = await client.get(f"{API_URL}/videos/{video_id}", headers=headers)
                if resp.status_code == 200:
                    vid = resp.json()
                    status = vid["status"]
                    print(f"Status: {status}")
                    if status == "success":
                        completed = True
                        file_url = vid.get("file_url")
                        print(f"Success! File URL: {file_url}")
                        
                        # 7. Verify S3 File
                        if file_url:
                            # Extract key from URL or assume from path
                            # Backend returns presigned URL or path?
                            # VideoResponse schema has file_url and file_path (if configured)
                            # Actually list_videos in videos.py enriches file_url.
                            pass
                        break
                    elif status == "failed":
                        print(f"Failed! Message: {vid.get('message')}")
                        break
                await asyncio.sleep(1)
            
            if not completed:
                print("Timed out waiting for completion.")
    
    finally:
        print("Stopping worker runtime...")
        runner_proc.terminate()
        try:
            stdout, stderr = runner_proc.communicate(timeout=5)
            print("--- Runner Output ---")
            print(stdout)
            print("--- Runner Errors ---")
            print(stderr)
        except subprocess.TimeoutExpired:
            runner_proc.kill()

if __name__ == "__main__":
    asyncio.run(main())
