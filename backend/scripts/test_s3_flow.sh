#!/bin/bash
set -e

echo "=== Starting S3 Flow Test ==="

# 1. Create a dummy video and job via python script
echo "[1/5] Creating job..."
docker exec -i vision-backend python3 <<EOF
import asyncio
import uuid
from app.db.session import AsyncSessionLocal
from app.db.models.video import Video
from app.db.models.user import User
from app.db.models.job_metadata import JobMetadata
from sqlalchemy import select
from datetime import datetime, timezone

async def create():
    async with AsyncSessionLocal() as db:
        # Get or create user
        stmt = select(User.id).limit(1)
        res = await db.execute(stmt)
        uid = res.scalar_one_or_none()
        
        if not uid:
            print("Creating dummy user...")
            u = User(email=f"test-{uuid.uuid4().hex}@test.com", hashed_password="pw", is_active=True)
            db.add(u)
            await db.commit()
            await db.refresh(u)
            uid = u.id
        
        print(f"Using User ID: {uid}")

        v = Video(
            name='S3 End-to-End Test', 
            status='pending', 
            owner_id=uid, 
            audio_path='dummy.wav',
            created_at=datetime.now(timezone.utc)
        )
        db.add(v)
        await db.commit()
        await db.refresh(v)
        
        # Create Job manually
        job_id = str(uuid.uuid4())
        j = JobMetadata(
            id=job_id, 
            video_id=v.id, 
            status='queued', 
            priority=100, 
            required_capabilities=['synthesis'],
            required_vram=8,
            created_at=datetime.now(timezone.utc)
        )
        db.add(j)
        await db.commit()
        print(f"CREATED_JOB_ID={job_id}")
        print(f"CREATED_VIDEO_ID={v.id}")

if __name__ == "__main__":
    asyncio.run(create())
EOF

# 2. Copy runner to backend container via host volume mount
echo "[2/5] Deploying worker runtime..."
cp worker_runtime/runner.py backend/runner_s3.py

# 3. Running worker
echo "[3/5] Running worker..."
# Using exec -d to run in background, redirecting logs
docker exec -d \
  -e S3_ENDPOINT_URL=http://minio:9000 \
  -e S3_ACCESS_KEY=minioadmin \
  -e S3_SECRET_KEY=minioadmin \
  -e S3_BUCKET_NAME=vision-avatar-storage \
  -e WORKER_SHARED_SECRET=change-me-worker \
  -e POLL_INTERVAL_SECONDS=2 \
  -e LOG_LEVEL=DEBUG \
  vision-backend sh -c "python3 /app/runner_s3.py > /app/worker.log 2>&1"

# 4. Wait for completion
echo "[4/5] Waiting for processing..."
sleep 15

# 5. Verify
echo "[5/5] Verifying results..."
docker exec -i vision-backend python3 <<EOF
import asyncio
import sys
import httpx
from app.db.session import AsyncSessionLocal
from app.db.models.job_metadata import JobMetadata
from app.core.storage import storage
from app.core.config import settings
from sqlalchemy import select

async def check():
    async with AsyncSessionLocal() as db:
        # Get latest JOB
        stmt = select(JobMetadata).order_by(JobMetadata.created_at.desc()).limit(1)
        result = await db.execute(stmt)
        job = result.scalar_one_or_none()
        
        if not job:
            print('FAILURE: No job found')
            sys.exit(1)
        
        print(f'Job {job.id}: Status={job.status}, Result={job.result_url}')
        
        if job.status != 'completed':
            print(f'FAILURE: Status is {job.status}, expected completed.')
            sys.exit(1)
            
        if not job.result_url:
             print('FAILURE: missing result_url')
             sys.exit(1)

        # Check key in S3
        try:
             url = storage.get_url(job.result_url)
             print(f'S3 URL: {url}')
             if 'http' not in url:
                 print('FAILURE: URL is not http')
                 sys.exit(1)
             
             # Verify content
             async with httpx.AsyncClient() as client:
                 resp = await client.get(url)
                 if resp.status_code != 200:
                     print(f'FAILURE: S3 GET returned {resp.status_code}')
                     sys.exit(1)
                 content = resp.content
                 if content != b"fake_video_content_from_remote_worker":
                     print(f'FAILURE: Content mismatch. Got: {content[:20]}...')
                     sys.exit(1)
             
             print("SUCCESS: Content verified from S3!")
             
        except Exception as e:
             print(f'FAILURE checking S3: {e}')
             sys.exit(1)

if __name__ == "__main__":
    asyncio.run(check())
EOF

# If verify fails (status != completed), print logs
if [ $? -ne 0 ]; then
    echo "=== WORKER LOGS ==="
    docker exec vision-backend cat /app/worker.log
fi
