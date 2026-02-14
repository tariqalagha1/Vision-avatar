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
