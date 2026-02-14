OpenAI Realtime API Integration Guide

## Overview

This guide explains how to integrate OpenAI's Realtime API (WebRTC) into Vision Avatar for real-time voice synthesis and avatar animation.

---

## Prerequisites

1. **OpenAI API Key** with access to Realtime API
2. **WebRTC Support** in your browser
3. **HTTPS** (required for WebRTC in production)

---

## Step 1: Add OpenAI Configuration

### Update Backend Configuration

Add to `backend/.env`:

```bash
# OpenAI Realtime API Configuration
OPENAI_API_KEY=sk-your-api-key-here
OPENAI_REALTIME_MODEL=gpt-4o-realtime-preview
OPENAI_REALTIME_VOICE=alloy  # Options: alloy, echo, fable, onyx, nova, shimmer
```

### Update Config File

Edit `backend/app/core/config.py`:

```python
class Settings(BaseSettings):
    # ... existing settings ...
    
    # OpenAI Realtime API
    OPENAI_API_KEY: str = ""
    OPENAI_REALTIME_MODEL: str = "gpt-4o-realtime-preview"
    OPENAI_REALTIME_VOICE: str = "alloy"
    OPENAI_REALTIME_ENABLED: bool = False
```

---

## Step 2: Install Required Dependencies

### Backend Dependencies

```bash
cd backend
pip install openai aiortc websockets
```

Add to `backend/requirements.txt`:

```
openai>=1.12.0
aiortc>=1.6.0
websockets>=12.0
```

### Frontend Dependencies

```bash
cd frontend
npm install @openai/realtime-api-beta
```

---

## Step 3: Create OpenAI Realtime Client

Create `backend/app/clients/openai_realtime_client.py`:

```python
"""
OpenAI Realtime API Client
Handles WebRTC connections for real-time voice synthesis
"""
import asyncio
import json
from typing import Optional, Callable
from openai import AsyncOpenAI
import logging

logger = logging.getLogger(__name__)

class OpenAIRealtimeClient:
    def __init__(self, api_key: str, model: str = "gpt-4o-realtime-preview"):
        self.client = AsyncOpenAI(api_key=api_key)
        self.model = model
        self.session = None
        
    async def create_session(
        self,
        voice: str = "alloy",
        instructions: str = "",
        on_audio_chunk: Optional[Callable] = None
    ):
        """
        Create a new Realtime API session
        
        Args:
            voice: Voice to use (alloy, echo, fable, onyx, nova, shimmer)
            instructions: System instructions for the model
            on_audio_chunk: Callback for audio chunks
        """
        try:
            # Create WebRTC session
            self.session = await self.client.realtime.sessions.create(
                model=self.model,
                voice=voice,
                instructions=instructions or "You are a helpful assistant.",
                modalities=["text", "audio"],
                turn_detection={
                    "type": "server_vad",
                    "threshold": 0.5,
                    "prefix_padding_ms": 300,
                    "silence_duration_ms": 200
                }
            )
            
            logger.info(f"Created Realtime session: {self.session.id}")
            return self.session
            
        except Exception as e:
            logger.error(f"Failed to create Realtime session: {e}")
            raise
    
    async def send_text(self, text: str):
        """Send text input to the model"""
        if not self.session:
            raise ValueError("No active session")
        
        await self.session.conversation.item.create({
            "type": "message",
            "role": "user",
            "content": [{"type": "input_text", "text": text}]
        })
        
        await self.session.response.create()
    
    async def send_audio(self, audio_data: bytes):
        """Send audio input to the model"""
        if not self.session:
            raise ValueError("No active session")
        
        await self.session.input_audio_buffer.append(audio_data)
    
    async def close_session(self):
        """Close the Realtime session"""
        if self.session:
            await self.session.close()
            self.session = None
            logger.info("Closed Realtime session")
```

---

## Step 4: Create WebRTC Endpoint

Create `backend/app/api/v1/realtime.py`:

```python
"""
OpenAI Realtime API Endpoints
WebRTC-based real-time voice synthesis
"""
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends
from app.core.config import settings
from app.clients.openai_realtime_client import OpenAIRealtimeClient
from app.api.deps import get_current_user
import logging

logger = logging.getLogger(__name__)
router = APIRouter()

@router.websocket("/ws/realtime")
async def realtime_websocket(
    websocket: WebSocket,
    # current_user = Depends(get_current_user)  # Uncomment for auth
):
    """
    WebSocket endpoint for OpenAI Realtime API
    Handles bidirectional audio streaming
    """
    await websocket.accept()
    
    if not settings.OPENAI_REALTIME_ENABLED:
        await websocket.send_json({
            "type": "error",
            "message": "OpenAI Realtime API is not enabled"
        })
        await websocket.close()
        return
    
    client = OpenAIRealtimeClient(
        api_key=settings.OPENAI_API_KEY,
        model=settings.OPENAI_REALTIME_MODEL
    )
    
    try:
        # Create session
        session = await client.create_session(
            voice=settings.OPENAI_REALTIME_VOICE,
            instructions="You are a helpful AI assistant for Vision Avatar."
        )
        
        await websocket.send_json({
            "type": "session.created",
            "session_id": session.id
        })
        
        # Handle messages
        while True:
            data = await websocket.receive()
            
            if "text" in data:
                message = data["text"]
                msg_data = json.loads(message)
                
                if msg_data["type"] == "input_text":
                    await client.send_text(msg_data["text"])
                    
            elif "bytes" in data:
                # Audio data
                await client.send_audio(data["bytes"])
                
    except WebSocketDisconnect:
        logger.info("WebSocket disconnected")
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        await websocket.send_json({
            "type": "error",
            "message": str(e)
        })
    finally:
        await client.close_session()
        await websocket.close()

@router.post("/realtime/token")
async def get_realtime_token(
    # current_user = Depends(get_current_user)  # Uncomment for auth
):
    """
    Get ephemeral token for client-side Realtime API connection
    """
    if not settings.OPENAI_REALTIME_ENABLED:
        return {"error": "OpenAI Realtime API is not enabled"}
    
    # Generate ephemeral token
    # Note: This is a placeholder - implement actual token generation
    return {
        "token": settings.OPENAI_API_KEY,  # In production, use ephemeral tokens
        "model": settings.OPENAI_REALTIME_MODEL,
        "voice": settings.OPENAI_REALTIME_VOICE
    }
```

---

## Step 5: Register Router

Update `backend/app/api/v1/router.py`:

```python
from app.api.v1 import realtime

# Add to router
api_router.include_router(
    realtime.router,
    prefix="/realtime",
    tags=["realtime"]
)
```

---

## Step 6: Frontend Integration

Create `frontend/src/services/openai-realtime.js`:

```javascript
/**
 * OpenAI Realtime API Service
 * Handles WebRTC connection for real-time voice synthesis
 */

export class OpenAIRealtimeService {
  constructor(apiBaseUrl) {
    this.apiBaseUrl = apiBaseUrl
    this.ws = null
    this.audioContext = null
    this.mediaStream = null
  }

  async connect() {
    // Get token from backend
    const response = await fetch(`${this.apiBaseUrl}/realtime/token`, {
      headers: {
        'Authorization': `Bearer ${localStorage.getItem('access_token')}`
      }
    })
    const { token, model, voice } = await response.json()

    // Connect to WebSocket
    const wsUrl = this.apiBaseUrl.replace('http', 'ws') + '/realtime/ws'
    this.ws = new WebSocket(wsUrl)

    this.ws.onopen = () => {
      console.log('Connected to OpenAI Realtime API')
    }

    this.ws.onmessage = (event) => {
      const data = JSON.parse(event.data)
      this.handleMessage(data)
    }

    this.ws.onerror = (error) => {
      console.error('WebSocket error:', error)
    }

    this.ws.onclose = () => {
      console.log('Disconnected from OpenAI Realtime API')
    }
  }

  async startAudioCapture() {
    this.audioContext = new AudioContext({ sampleRate: 24000 })
    this.mediaStream = await navigator.mediaDevices.getUserMedia({ audio: true })

    const source = this.audioContext.createMediaStreamSource(this.mediaStream)
    const processor = this.audioContext.createScriptProcessor(4096, 1, 1)

    processor.onaudioprocess = (e) => {
      const audioData = e.inputBuffer.getChannelData(0)
      const int16Array = this.float32ToInt16(audioData)
      this.sendAudio(int16Array.buffer)
    }

    source.connect(processor)
    processor.connect(this.audioContext.destination)
  }

  sendText(text) {
    if (this.ws && this.ws.readyState === WebSocket.OPEN) {
      this.ws.send(JSON.stringify({
        type: 'input_text',
        text: text
      }))
    }
  }

  sendAudio(audioBuffer) {
    if (this.ws && this.ws.readyState === WebSocket.OPEN) {
      this.ws.send(audioBuffer)
    }
  }

  handleMessage(data) {
    switch (data.type) {
      case 'session.created':
        console.log('Session created:', data.session_id)
        break
      case 'response.audio.delta':
        // Handle audio response
        this.playAudio(data.delta)
        break
      case 'response.text.delta':
        // Handle text response
        console.log('Text:', data.delta)
        break
      case 'error':
        console.error('Error:', data.message)
        break
    }
  }

  playAudio(audioData) {
    // Implement audio playback
    // Convert base64 to audio and play
  }

  float32ToInt16(float32Array) {
    const int16Array = new Int16Array(float32Array.length)
    for (let i = 0; i < float32Array.length; i++) {
      const s = Math.max(-1, Math.min(1, float32Array[i]))
      int16Array[i] = s < 0 ? s * 0x8000 : s * 0x7FFF
    }
    return int16Array
  }

  disconnect() {
    if (this.ws) {
      this.ws.close()
    }
    if (this.mediaStream) {
      this.mediaStream.getTracks().forEach(track => track.stop())
    }
    if (this.audioContext) {
      this.audioContext.close()
    }
  }
}
```

---

## Step 7: Use in Vue Component

Example usage in `frontend/src/views/video-edit/edit/EditText.vue`:

```vue
<script setup>
import { ref, onMounted, onUnmounted } from 'vue'
import { OpenAIRealtimeService } from '@/services/openai-realtime'

const realtimeService = ref(null)
const isConnected = ref(false)

onMounted(async () => {
  realtimeService.value = new OpenAIRealtimeService('http://localhost:8000/api/v1')
  await realtimeService.value.connect()
  isConnected.value = true
})

onUnmounted(() => {
  if (realtimeService.value) {
    realtimeService.value.disconnect()
  }
})

const sendMessage = (text) => {
  if (realtimeService.value) {
    realtimeService.value.sendText(text)
  }
}
</script>
```

---

## Step 8: Enable in Production

### Update `.env` for Production

```bash
OPENAI_API_KEY=sk-your-production-key
OPENAI_REALTIME_ENABLED=true
OPENAI_REALTIME_MODEL=gpt-4o-realtime-preview
OPENAI_REALTIME_VOICE=alloy
```

### Configure HTTPS

WebRTC requires HTTPS in production. Use Nginx with SSL:

```nginx
server {
    listen 443 ssl http2;
    server_name your-domain.com;

    ssl_certificate /path/to/cert.pem;
    ssl_certificate_key /path/to/key.pem;

    location /api/v1/realtime/ws {
        proxy_pass http://localhost:8000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host $host;
    }
}
```

---

## Testing

### Test WebSocket Connection

```bash
# Install wscat
npm install -g wscat

# Test connection
wscat -c ws://localhost:8000/api/v1/realtime/ws
```

### Test from Browser Console

```javascript
const ws = new WebSocket('ws://localhost:8000/api/v1/realtime/ws')
ws.onopen = () => console.log('Connected')
ws.onmessage = (e) => console.log('Message:', e.data)
ws.send(JSON.stringify({ type: 'input_text', text: 'Hello!' }))
```

---

## Cost Considerations

OpenAI Realtime API pricing (as of 2024):
- **Audio Input**: $0.06 / minute
- **Audio Output**: $0.24 / minute
- **Text Input**: $5.00 / 1M tokens
- **Text Output**: $20.00 / 1M tokens

**Recommendation**: Implement usage limits and monitoring.

---

## Security Best Practices

1. **Never expose API keys** in frontend code
2. **Use ephemeral tokens** for client connections
3. **Implement rate limiting** on WebSocket endpoints
4. **Validate user authentication** before allowing connections
5. **Monitor usage** to prevent abuse
6. **Use HTTPS/WSS** in production

---

## Troubleshooting

### Issue: WebSocket Connection Fails

**Solution:**
- Check if backend is running
- Verify CORS settings
- Ensure WebSocket support in proxy/load balancer

### Issue: No Audio Output

**Solution:**
- Check browser audio permissions
- Verify AudioContext is created
- Check audio format compatibility

### Issue: High Latency

**Solution:**
- Use lower audio quality settings
- Implement audio buffering
- Check network connection

---

## Next Steps

1. **Enable OpenAI Realtime API** in `.env`
2. **Add your API key**
3. **Test WebSocket connection**
4. **Integrate into video edit view**
5. **Monitor usage and costs**

For more information, see:
- [OpenAI Realtime API Docs](https://platform.openai.com/docs/guides/realtime)
- [WebRTC Documentation](https://webrtc.org/getting-started/overview)
