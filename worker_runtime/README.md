# GPU Worker Runtime

Remote execution plane for Vision Avatar. Runs on cloud GPU VMs and pulls jobs from the control-plane backend.

## Quick Start (Dry Run — No GPU Required)

```bash
# Set environment variables
export CONTROL_PLANE_URL=http://localhost:8000
export WORKER_ID=worker-dev-01
export WORKER_SHARED_SECRET=change-me-worker
export WORKER_CAPABILITIES=synthesis
export WORKER_MAX_VRAM=24
export DRY_RUN=true

# Install deps and run
pip install -r requirements.txt
python runner.py
```

## Docker

```bash
docker compose -f docker-compose.worker.yml up --build
```

## Environment Variables

| Variable | Required | Default | Description |
|:---|:---:|:---|:---|
| `CONTROL_PLANE_URL` | ✅ | `http://localhost:8000` | Main backend URL |
| `WORKER_ID` | ✅ | auto-generated | Unique worker identifier |
| `WORKER_SHARED_SECRET` | ✅ | `change-me-worker` | Auth token for control plane |
| `WORKER_CAPABILITIES` | | `synthesis` | Comma-separated capabilities |
| `WORKER_MAX_VRAM` | | `24` | Max GPU VRAM in GB |
| `WORKER_GPUS_JSON` | | | JSON array of GPU objects |
| `POLL_INTERVAL_SECONDS` | | `5` | Seconds between polls |
| `DRY_RUN` | | `false` | Skip real rendering |
| `LOG_LEVEL` | | `INFO` | Logging level |

## Architecture

```
┌──────────────────────────┐         ┌──────────────────────────┐
│   Control Plane (API)    │         │  GPU Worker Runtime      │
│   /api/v1/worker-jobs/   │◀────────│  runner.py               │
│   claim, progress,       │────────▶│                          │
│   complete, payload      │         │  1. Poll for jobs        │
└──────────────────────────┘         │  2. Download payload     │
                                     │  3. Execute render       │
                                     │  4. Upload result        │
                                     │  5. Report completion    │
                                     └──────────────────────────┘
```
