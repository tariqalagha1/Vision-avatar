# Vision Avatar - Troubleshooting Guide

## Issue: "Video Create failed, please try again later"

### Root Cause
The error occurs because the **external AI services** (F2F and TTS) are not running or not properly configured.

---

## Required Services

The Vision Avatar platform requires 3 services to function:

1. **Backend API** (FastAPI) - ✅ Running on port 8000
2. **F2F Service** (Face-to-Face AI) - ❌ Not configured
3. **TTS Service** (Text-to-Speech AI) - ❌ Not configured

---

## Solution Options

### Option 1: Use Mock Services (For Development/Testing)

If you don't have access to the actual F2F and TTS services, you can create mock services for testing:

#### Step 1: Create Mock F2F Service

```bash
# Create a simple mock F2F service
cd backend
mkdir -p mock_services
cat > mock_services/mock_f2f.py << 'EOF'
from fastapi import FastAPI, File, UploadFile
from fastapi.responses import JSONResponse
import uvicorn

app = FastAPI()

@app.post("/api/generate")
async def generate_video(
    video: UploadFile = File(...),
    audio: UploadFile = File(...),
):
    """Mock F2F video generation endpoint"""
    return JSONResponse({
        "code": 0,
        "message": "Success",
        "data": {
            "video_url": "http://localhost:8080/mock_video.mp4",
            "status": "completed"
        }
    })

@app.get("/health")
async def health():
    return {"status": "healthy"}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8080)
EOF

# Run the mock F2F service
python mock_services/mock_f2f.py &
```

#### Step 2: Create Mock TTS Service

```bash
cat > mock_services/mock_tts.py << 'EOF'
from fastapi import FastAPI, File, UploadFile
from fastapi.responses import JSONResponse
import uvicorn

app = FastAPI()

@app.post("/api/preprocess_and_train")
async def preprocess_and_train(
    reference_audio: str,
    lang: str = "en"
):
    """Mock TTS voice training endpoint"""
    return JSONResponse({
        "code": 0,
        "message": "Success",
        "asr_format_audio_url": "http://localhost:8081/mock_audio.wav",
        "reference_audio_text": "Mock transcription text"
    })

@app.post("/api/synthesize")
async def synthesize(
    text: str,
    voice_id: str,
    lang: str = "en"
):
    """Mock TTS synthesis endpoint"""
    return JSONResponse({
        "code": 0,
        "message": "Success",
        "audio_url": "http://localhost:8081/mock_synthesized.wav"
    })

@app.get("/health")
async def health():
    return {"status": "healthy"}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8081)
EOF

# Run the mock TTS service
python mock_services/mock_tts.py &
```

#### Step 3: Update Backend Configuration

```bash
# Update .env file
cat >> backend/.env << 'EOF'

# Mock AI Services
F2F_SERVICE_URL=http://localhost:8080
TTS_SERVICE_URL=http://localhost:8081
EOF

# Restart backend
# Kill the existing backend process and restart
```

---

### Option 2: Configure Real AI Services

If you have access to the actual F2F and TTS services:

#### Step 1: Deploy F2F Service

```bash
# Clone and deploy the F2F service (example)
git clone <f2f-service-repo>
cd f2f-service
docker-compose up -d
```

#### Step 2: Deploy TTS Service

```bash
# Clone and deploy the TTS service (example)
git clone <tts-service-repo>
cd tts-service
docker-compose up -d
```

#### Step 3: Update Backend Configuration

```bash
# Update backend/.env with actual service URLs
F2F_SERVICE_URL=http://your-f2f-service:8080
TTS_SERVICE_URL=http://your-tts-service:8081
```

---

### Option 3: Use Cloud AI Services

Replace F2F and TTS with cloud alternatives:

#### For Video Generation (F2F Alternative):
- **D-ID** - https://www.d-id.com/
- **Synthesia** - https://www.synthesia.io/
- **HeyGen** - https://www.heygen.com/

#### For Voice Cloning (TTS Alternative):
- **ElevenLabs** - https://elevenlabs.io/
- **Play.ht** - https://play.ht/
- **Resemble AI** - https://www.resemble.ai/

You would need to modify the client code in:
- `backend/app/clients/f2f_client.py`
- `backend/app/clients/tts_client.py`

---

## Verification Steps

### 1. Check Service Health

```bash
# Check backend
curl http://localhost:8000/health

# Check F2F service
curl http://localhost:8080/health

# Check TTS service
curl http://localhost:8081/health
```

### 2. Check Backend Logs

```bash
# View backend logs
cd backend
tail -f logs/app.log
```

### 3. Check Frontend Console

Open browser DevTools (F12) and check:
- Network tab for failed API calls
- Console tab for JavaScript errors

---

## Common Issues

### Issue 1: Connection Refused

**Symptom:** `Connection refused` or `ECONNREFUSED`

**Solution:**
- Ensure F2F and TTS services are running
- Check firewall settings
- Verify service URLs in `.env` file

### Issue 2: Timeout Errors

**Symptom:** Request timeout after 30 seconds

**Solution:**
- Increase timeout in `backend/app/clients/`
- Check service performance
- Ensure sufficient resources (CPU/RAM)

### Issue 3: Authentication Errors

**Symptom:** `401 Unauthorized` or `403 Forbidden`

**Solution:**
- Check API keys in `.env` file
- Verify service credentials
- Ensure JWT tokens are valid

---

## Development Workflow

For development without AI services:

1. **Use Mock Services** (Option 1 above)
2. **Disable Video Generation** temporarily:
   - Comment out video synthesis in `backend/app/tasks/video_tasks.py`
   - Return mock success responses
3. **Focus on UI/UX** development first
4. **Integrate real services** later

---

## Production Deployment

For production, you MUST have:

1. ✅ Backend API deployed and running
2. ✅ PostgreSQL database configured
3. ✅ Redis for Celery tasks
4. ✅ F2F service deployed (or cloud alternative)
5. ✅ TTS service deployed (or cloud alternative)
6. ✅ S3-compatible storage for media files
7. ✅ Nginx reverse proxy
8. ✅ SSL certificates

---

## Quick Fix for Testing

If you just want to test the UI without video generation:

```bash
# Temporarily disable video generation
cd backend/app/tasks

# Edit video_tasks.py - add this at the top of generate_video_task function:
# return {"status": "success", "video_url": "http://example.com/mock.mp4"}
```

This will make video generation appear to succeed without actually calling the AI services.

---

## Support

If you continue to have issues:

1. Check the backend logs: `backend/logs/app.log`
2. Check browser console for errors
3. Verify all services are running: `docker ps` or `ps aux | grep python`
4. Review the `.env` configuration
5. Test API endpoints directly with `curl` or Postman

---

## Next Steps

1. **Choose a solution** from the options above
2. **Implement the chosen solution**
3. **Restart all services**
4. **Test avatar creation** again
5. **Test video generation**

The platform is fully functional for UI/UX, authentication, and data management. The only missing piece is the AI service integration.
