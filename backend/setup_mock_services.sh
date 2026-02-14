#!/bin/bash

# Setup Mock AI Services for Vision Avatar
# This script creates and runs mock F2F and TTS services for development/testing

echo "🚀 Setting up Mock AI Services for Vision Avatar..."

# Create mock services directory
mkdir -p mock_services
cd mock_services

# Create Mock F2F Service
echo "📝 Creating Mock F2F Service..."
cat > mock_f2f.py << 'EOF'
"""
Mock F2F (Face-to-Face) Service
Simulates video generation without actual AI processing
"""
from fastapi import FastAPI, File, UploadFile, Form
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
import uvicorn
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Mock F2F Service")

# Enable CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.post("/api/generate")
async def generate_video(
    video: UploadFile = File(...),
    audio: UploadFile = File(...),
):
    """Mock F2F video generation endpoint"""
    logger.info(f"Received video generation request: video={video.filename}, audio={audio.filename}")
    
    return JSONResponse({
        "code": 0,
        "message": "Success",
        "data": {
            "video_url": "http://localhost:8080/mock_video.mp4",
            "status": "completed",
            "duration": 10.5
        }
    })

@app.get("/health")
async def health():
    return {"status": "healthy", "service": "mock-f2f"}

@app.get("/")
async def root():
    return {"message": "Mock F2F Service", "version": "1.0.0"}

if __name__ == "__main__":
    logger.info("🎬 Starting Mock F2F Service on port 8080...")
    uvicorn.run(app, host="0.0.0.0", port=8080, log_level="info")
EOF

# Create Mock TTS Service
echo "📝 Creating Mock TTS Service..."
cat > mock_tts.py << 'EOF'
"""
Mock TTS (Text-to-Speech) Service
Simulates voice cloning and synthesis without actual AI processing
"""
from fastapi import FastAPI, File, UploadFile
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import uvicorn
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Mock TTS Service")

# Enable CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class PreprocessRequest(BaseModel):
    reference_audio: str
    lang: str = "en"

class SynthesizeRequest(BaseModel):
    text: str
    voice_id: str
    lang: str = "en"

@app.post("/api/preprocess_and_train")
async def preprocess_and_train(request: PreprocessRequest):
    """Mock TTS voice training endpoint"""
    logger.info(f"Received voice training request: audio={request.reference_audio}, lang={request.lang}")
    
    return JSONResponse({
        "code": 0,
        "message": "Success",
        "asr_format_audio_url": "http://localhost:8081/mock_audio.wav",
        "reference_audio_text": "This is a mock transcription of the training audio."
    })

@app.post("/api/synthesize")
async def synthesize(request: SynthesizeRequest):
    """Mock TTS synthesis endpoint"""
    logger.info(f"Received synthesis request: text={request.text[:50]}..., voice={request.voice_id}")
    
    return JSONResponse({
        "code": 0,
        "message": "Success",
        "audio_url": "http://localhost:8081/mock_synthesized.wav",
        "duration": 5.2
    })

@app.get("/health")
async def health():
    return {"status": "healthy", "service": "mock-tts"}

@app.get("/")
async def root():
    return {"message": "Mock TTS Service", "version": "1.0.0"}

if __name__ == "__main__":
    logger.info("🎤 Starting Mock TTS Service on port 8081...")
    uvicorn.run(app, host="0.0.0.0", port=8081, log_level="info")
EOF

# Create startup script
echo "📝 Creating startup script..."
cat > start_mocks.sh << 'EOF'
#!/bin/bash
echo "🚀 Starting Mock AI Services..."

# Start F2F service in background
python mock_f2f.py > f2f.log 2>&1 &
F2F_PID=$!
echo "✅ Mock F2F Service started (PID: $F2F_PID)"

# Start TTS service in background
python mock_tts.py > tts.log 2>&1 &
TTS_PID=$!
echo "✅ Mock TTS Service started (PID: $TTS_PID)"

# Save PIDs
echo $F2F_PID > f2f.pid
echo $TTS_PID > tts.pid

echo ""
echo "📊 Service Status:"
echo "  F2F Service: http://localhost:8080 (PID: $F2F_PID)"
echo "  TTS Service: http://localhost:8081 (PID: $TTS_PID)"
echo ""
echo "📝 Logs:"
echo "  F2F: tail -f mock_services/f2f.log"
echo "  TTS: tail -f mock_services/tts.log"
echo ""
echo "🛑 To stop services: ./stop_mocks.sh"
EOF

# Create stop script
cat > stop_mocks.sh << 'EOF'
#!/bin/bash
echo "🛑 Stopping Mock AI Services..."

if [ -f f2f.pid ]; then
    F2F_PID=$(cat f2f.pid)
    kill $F2F_PID 2>/dev/null && echo "✅ Stopped F2F Service (PID: $F2F_PID)" || echo "⚠️  F2F Service not running"
    rm f2f.pid
fi

if [ -f tts.pid ]; then
    TTS_PID=$(cat tts.pid)
    kill $TTS_PID 2>/dev/null && echo "✅ Stopped TTS Service (PID: $TTS_PID)" || echo "⚠️  TTS Service not running"
    rm tts.pid
fi

echo "✅ All mock services stopped"
EOF

chmod +x start_mocks.sh stop_mocks.sh

cd ..

# Update .env file
echo ""
echo "📝 Updating .env configuration..."
if ! grep -q "F2F_SERVICE_URL" .env; then
    echo "" >> .env
    echo "# Mock AI Services" >> .env
    echo "F2F_SERVICE_URL=http://localhost:8080" >> .env
    echo "TTS_SERVICE_URL=http://localhost:8081" >> .env
    echo "✅ Added service URLs to .env"
else
    echo "⚠️  Service URLs already in .env, skipping..."
fi

echo ""
echo "✅ Mock services setup complete!"
echo ""
echo "📋 Next steps:"
echo "  1. Start mock services: cd backend/mock_services && ./start_mocks.sh"
echo "  2. Restart backend: cd backend && uvicorn app.main:app --reload"
echo "  3. Test avatar creation in the browser"
echo ""
echo "🔍 Verify services are running:"
echo "  curl http://localhost:8080/health"
echo "  curl http://localhost:8081/health"
