"""
Text-to-Speech (TTS) GPU Service Client
Handles voice cloning and audio generation.
"""

import httpx
from typing import Dict, Any, Optional
from loguru import logger


class TTSClient:
    """
    Client for TTS voice cloning and audio generation service.
    
    Replaces: src/main/api/tts.js from Electron version
    """
    
    def __init__(self, base_url: str, timeout: float = 120.0):
        """
        Initialize TTS client.
        
        Args:
            base_url: Base URL of TTS service (e.g., http://localhost:18180)
            timeout: Request timeout in seconds (default: 2 minutes)
        """
        self.base_url = base_url.rstrip('/')
        self.timeout = timeout
        self.client = httpx.AsyncClient(
            timeout=httpx.Timeout(timeout),
            follow_redirects=True
        )
    
    async def generate_audio(
        self,
        text: str,
        reference_audio: str,
        reference_text: str,
        language: str = "zh",
        speed: float = 1.0
    ) -> bytes:
        """
        Generate audio from text using voice cloning.
        
        Args:
            text: Text to synthesize
            reference_audio: Path or URL to reference audio for voice cloning
            reference_text: Transcript of reference audio
            language: Language code (zh, en, etc.)
            speed: Speech speed multiplier (0.5-2.0)
        
        Returns:
            Audio data as bytes (WAV format)
        
        Raises:
            httpx.HTTPError: If request fails
        """
        payload = {
            "text": text,
            "reference_audio": reference_audio,
            "reference_text": reference_text,
            "language": language,
            "speed": speed
        }
        
        logger.info(f"TTS generate audio: text_len={len(text)}, ref_audio={reference_audio}")
        logger.debug(f"TTS payload: {payload}")
        
        try:
            response = await self.client.post(
                f"{self.base_url}/v1/invoke",
                json=payload
            )
            response.raise_for_status()
            
            # Response is audio bytes (arraybuffer in original JS)
            audio_data = response.content
            logger.info(f"TTS audio generated: size={len(audio_data)} bytes")
            
            return audio_data
            
        except httpx.HTTPError as e:
            logger.error(f"TTS generate audio failed: {e}")
            raise
        except Exception as e:
            logger.error(f"TTS generate audio unexpected error: {e}")
            raise
    
    async def train_voice(
        self,
        audio_path: str,
        language: str = "zh",
        speaker_name: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Train a voice model from audio file.
        
        This preprocesses audio and creates a voice profile for cloning.
        
        Args:
            audio_path: Path to training audio file (relative to TTS service)
            language: Language code
            speaker_name: Optional speaker identifier
        
        Returns:
            Response dict with structure:
            {
                "code": 0,  # Success code
                "msg": "Success",
                "data": {
                    "voice_id": "...",
                    "asr_format_audio_url": "...",
                    "reference_text": "..."
                }
            }
        
        Raises:
            httpx.HTTPError: If request fails
        """
        payload = {
            "audio_path": audio_path,
            "language": language
        }
        
        if speaker_name:
            payload["speaker_name"] = speaker_name
        
        logger.info(f"TTS train voice: audio={audio_path}, language={language}")
        logger.debug(f"TTS train payload: {payload}")
        
        try:
            response = await self.client.post(
                f"{self.base_url}/v1/preprocess_and_tran",
                json=payload
            )
            response.raise_for_status()
            result = response.json()
            
            logger.info(f"TTS train response: {result}")
            return result
            
        except httpx.HTTPError as e:
            logger.error(f"TTS train voice failed: {e}")
            raise
        except Exception as e:
            logger.error(f"TTS train voice unexpected error: {e}")
            raise
    
    async def close(self):
        """Close the HTTP client."""
        await self.client.aclose()
    
    async def __aenter__(self):
        """Async context manager entry."""
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        await self.close()


from app.core.config import settings
tts_client = TTSClient(base_url=settings.TTS_SERVICE_URL)
