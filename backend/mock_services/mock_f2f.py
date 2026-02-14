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
