"""
ElevenLabs TTS Provider.
Handles high-quality audio generation using ElevenLabs API.
"""

import httpx
from typing import Optional, List, Dict, Any
from loguru import logger
from app.core.config import settings

class ElevenLabsProvider:
    """
    Client for ElevenLabs Text-to-Speech API.
    """
    
    def __init__(self, api_key: str, timeout: float = 60.0):
        """
        Initialize ElevenLabs provider.
        """
        self.api_key = api_key
        self.base_url = "https://api.elevenlabs.io/v1"
        self.timeout = timeout
        self.headers = {
            "xi-api-key": api_key,
            "Content-Type": "application/json"
        }

    async def generate_audio(
        self,
        text: str,
        voice_id: str,
        model_id: str = "eleven_monolingual_v1",
    ) -> bytes:
        """
        Generate audio from text using ElevenLabs.
        """
        url = f"{self.base_url}/text-to-speech/{voice_id}"
        
        payload = {
            "text": text,
            "model_id": model_id,
            "voice_settings": {
                "stability": 0.5,
                "similarity_boost": 0.75
            }
        }
        
        logger.info(f"ElevenLabs generate audio: text_len={len(text)}, voice_id={voice_id}")
        
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            try:
                response = await client.post(url, json=payload, headers=self.headers)
                response.raise_for_status()
                
                audio_data = response.content
                logger.info(f"ElevenLabs audio generated: size={len(audio_data)} bytes")
                
                return audio_data
                
            except httpx.HTTPError as e:
                logger.error(f"ElevenLabs generate audio failed: {e}")
                if e.response:
                    logger.error(f"Response details: {e.response.text}")
                raise
            except Exception as e:
                logger.error(f"ElevenLabs generate audio unexpected error: {e}")
                raise

    async def get_voices(self) -> List[Dict[str, Any]]:
        """
        Get list of available ElevenLabs voices.
        """
        url = f"{self.base_url}/voices"
        
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            try:
                response = await client.get(url, headers=self.headers)
                response.raise_for_status()
                data = response.json()
                return data.get("voices", [])
            except Exception as e:
                logger.error(f"ElevenLabs get voices failed: {e}")
                raise
