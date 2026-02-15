# ──────────────────────────────────────────────────────────
#  GPU Worker Runtime — Dockerfile
#  Runs on cloud GPU VMs to pull and execute rendering jobs.
# ──────────────────────────────────────────────────────────

FROM python:3.12-slim

WORKDIR /worker

# Install system deps (minimal)
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Install Python deps
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy worker code
COPY runner.py .

# Default environment (override in docker-compose or k8s)
ENV CONTROL_PLANE_URL=http://host.docker.internal:8000
ENV WORKER_ID=worker-gpu-01
ENV WORKER_SHARED_SECRET=change-me-worker
ENV WORKER_CAPABILITIES=synthesis
ENV WORKER_MAX_VRAM=24
ENV POLL_INTERVAL_SECONDS=5
ENV DRY_RUN=false
ENV LOG_LEVEL=INFO

CMD ["python", "-u", "runner.py"]
