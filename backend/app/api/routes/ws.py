"""
WebSocket endpoint for real-time video synthesis progress.
Replaces the Electron polling loop (loopPending) with push-based updates.
"""

import asyncio
import json

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from loguru import logger

from app.db.session import get_db, AsyncSessionLocal
from app.db.models.video import Video
from app.core.security import decode_token

router = APIRouter()


class ConnectionManager:
    """Manages active WebSocket connections per user."""

    def __init__(self):
        self.active_connections: dict[int, list[WebSocket]] = {}

    async def connect(self, websocket: WebSocket, user_id: int):
        await websocket.accept()
        if user_id not in self.active_connections:
            self.active_connections[user_id] = []
        self.active_connections[user_id].append(websocket)
        logger.info(f"WebSocket connected: user_id={user_id}")

    def disconnect(self, websocket: WebSocket, user_id: int):
        if user_id in self.active_connections:
            self.active_connections[user_id].remove(websocket)
            if not self.active_connections[user_id]:
                del self.active_connections[user_id]
        logger.info(f"WebSocket disconnected: user_id={user_id}")

    async def send_to_user(self, user_id: int, message: dict):
        if user_id in self.active_connections:
            for connection in self.active_connections[user_id]:
                try:
                    await connection.send_json(message)
                except Exception:
                    pass


manager = ConnectionManager()


@router.websocket("/ws/videos")
async def video_progress_ws(
    websocket: WebSocket,
    token: str = Query(...),
):
    """
    WebSocket endpoint for real-time video synthesis progress.
    Client connects with: ws://host/api/v1/ws/videos?token=<jwt_token>

    Sends JSON messages:
    {
        "type": "video_progress",
        "video_id": 123,
        "status": "pending",
        "progress": 45,
        "message": "Processing...",
        "file_url": null
    }
    """
    # Authenticate via token query param
    payload = decode_token(token)
    if not payload or payload.get("type") != "access":
        await websocket.close(code=4001, reason="Invalid token")
        return

    user_id = int(payload["sub"])
    await manager.connect(websocket, user_id)

    try:
        # Poll for video status changes and push updates
        while True:
            async with AsyncSessionLocal() as db:
                result = await db.execute(
                    select(Video).where(
                        Video.owner_id == user_id,
                        Video.status.in_(["waiting", "pending"]),
                    )
                )
                active_videos = result.scalars().all()

                for video in active_videos:
                    await websocket.send_json({
                        "type": "video_progress",
                        "video_id": video.id,
                        "status": video.status,
                        "progress": video.progress or 0,
                        "message": video.message,
                        "file_url": None,
                    })

            # Also listen for client messages (e.g., ping)
            try:
                data = await asyncio.wait_for(websocket.receive_text(), timeout=3.0)
                if data == "ping":
                    await websocket.send_json({"type": "pong"})
            except asyncio.TimeoutError:
                pass

    except WebSocketDisconnect:
        manager.disconnect(websocket, user_id)
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        manager.disconnect(websocket, user_id)
