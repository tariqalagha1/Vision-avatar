"""
Face2Face (F2F) GPU Service Client
Handles video synthesis by combining audio with avatar video.
"""

import httpx
from typing import Dict, Any, Optional
from loguru import logger


class F2FClient:
    """
    Client for Face2Face video synthesis service.
    
    Replaces: src/main/api/f2f.js from Electron version
    """
    
    def __init__(self, base_url: str, timeout: float = 300.0):
        """
        Initialize F2F client.
        
        Args:
            base_url: Base URL of F2F service (e.g., http://localhost:8383/easy)
            timeout: Request timeout in seconds (default: 5 minutes for GPU processing)
        """
        self.base_url = base_url.rstrip('/')
        self.timeout = timeout
        self.client = httpx.AsyncClient(
            timeout=httpx.Timeout(timeout),
            follow_redirects=True
        )
    
    async def submit_video(
        self,
        audio_url: str,
        video_url: str,
        code: str,
        chaofen: int = 0,
        watermark_switch: int = 0,
        pn: int = 1
    ) -> Dict[str, Any]:
        """
        Submit a video synthesis job to F2F service.
        
        Args:
            audio_url: Path or URL to audio file
            video_url: Path or URL to avatar video file
            code: Unique task identifier (UUID)
            chaofen: Super resolution flag (0=off, 1=on)
            watermark_switch: Watermark flag (0=off, 1=on)
            pn: Processing number/priority
        
        Returns:
            Response dict with structure:
            {
                "code": 10000,  # Success code
                "msg": "Success message",
                "data": {...}
            }
        
        Raises:
            httpx.HTTPError: If request fails
        """
        payload = {
            "audio_url": audio_url,
            "video_url": video_url,
            "code": code,
            "chaofen": chaofen,
            "watermark_switch": watermark_switch,
            "pn": pn
        }
        
        logger.info(f"F2F submit request: code={code}, audio={audio_url}, video={video_url}")
        logger.debug(f"F2F submit payload: {payload}")
        
        try:
            response = await self.client.post(
                f"{self.base_url}/submit",
                json=payload
            )
            response.raise_for_status()
            result = response.json()
            
            logger.info(f"F2F submit response: {result}")
            return result
            
        except httpx.HTTPError as e:
            logger.error(f"F2F submit failed: {e}")
            raise
        except Exception as e:
            logger.error(f"F2F submit unexpected error: {e}")
            raise
    
    async def query_status(self, code: str) -> Dict[str, Any]:
        """
        Query the status of a video synthesis job.
        
        Args:
            code: Task identifier from submit_video()
        
        Returns:
            Response dict with structure:
            {
                "code": 10000,
                "msg": "Success",
                "data": {
                    "status": 1,  # 1=processing, 2=success, 3=failed
                    "progress": 50,  # 0-100
                    "msg": "Processing...",
                    "result": "path/to/output.mp4"  # Only present when status=2
                }
            }
        
        Status codes:
            - 10000: Success (check data.status for job status)
            - 9999: System error
            - 10002: Task not found
            - 10003: Invalid parameters
        
        Job statuses (data.status):
            - 1: Processing
            - 2: Success (result available)
            - 3: Failed
        """
        logger.debug(f"F2F query status: code={code}")
        
        try:
            response = await self.client.get(
                f"{self.base_url}/query",
                params={"code": code}
            )
            response.raise_for_status()
            result = response.json()
            
            # Log only on status changes or errors
            if result.get("code") != 10000 or result.get("data", {}).get("status") in (2, 3):
                logger.info(f"F2F status update: code={code}, result={result}")
            
            return result
            
        except httpx.HTTPError as e:
            logger.error(f"F2F query failed: code={code}, error={e}")
            raise
        except Exception as e:
            logger.error(f"F2F query unexpected error: code={code}, error={e}")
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
f2f_client = F2FClient(base_url=settings.F2F_SERVICE_URL)
