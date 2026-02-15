"""
Legacy Executor Service
Houses the business logic for video synthesis, extracted from Celery tasks.
"""

import asyncio
import time
import uuid
import os
from loguru import logger
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.models.video import Video
from app.db.models.avatar_model import AvatarModel
from app.db.models.voice import Voice
from app.services.f2f_client import F2FClient
from app.core.storage import storage

class LegacyExecutor:
    """
    Handles the execution of video synthesis jobs.
    This replaces the heavy logic previously located in Celery workers.
    """

    @staticmethod
    async def execute_synthesis(video_id: int, user_id: int, db: Session):
        """
        Full video synthesis pipeline:
        1. Generate audio via TTS (if no custom audio uploaded)
        2. Submit video synthesis job to Face2Face service
        3. Poll for completion
        4. Update video record with result
        """
        f2f = F2FClient(base_url=settings.F2F_SERVICE_URL)

        try:
            # 1. Load video record
            video = db.query(Video).filter(Video.id == video_id, Video.owner_id == user_id).first()
            if not video:
                logger.error(f"Video not found: id={video_id}")
                return {"error": "Video not found"}

            video.status = "pending"
            video.message = "Submitting task..."
            db.commit()

            # 2. Load model
            model = db.query(AvatarModel).filter(AvatarModel.id == video.model_id).first()
            if not model:
                video.status = "failed"
                video.message = "Avatar model not found"
                db.commit()
                return {"error": "Model not found"}

            # 3. Generate audio if needed
            audio_path = video.audio_path
            if not audio_path:
                voice = db.query(Voice).filter(
                    Voice.id == (video.voice_id or model.voice_id)
                ).first()

                if not voice:
                    if settings.MOCK_GPU_SERVICES:
                        logger.warning("MOCK: Voice profile not found, using placeholder for synthesis")
                        audio_path = model.video_path
                    else:
                        video.status = "failed"
                        video.message = "Voice profile not found"
                        db.commit()
                        return {"error": "Voice not found"}

                if not audio_path:
                    video.message = "Generating audio..."
                    db.commit()

                    try:
                        from app.voice.voice_router import voice_router
                        
                        # Determine voice ID
                        if video.external_voice_id:
                            voice_id = video.external_voice_id
                        elif voice:
                            # For internal voices, we check if they have an ElevenLabs ID stored in asr_format_audio_url
                            voice_id = voice.asr_format_audio_url if voice.asr_format_audio_url and not voice.asr_format_audio_url.startswith('users/') else "pNInz6obpg8nEByWvOm3"
                        else:
                            voice_id = "pNInz6obpg8nEByWvOm3"

                        internal_data = {
                            "asr_format_audio_url": voice.asr_format_audio_url if voice else None,
                            "reference_text": voice.reference_audio_text if voice else None
                        } if voice else None

                        # Delegate to Voice Router
                        audio_path = await voice_router.generate_audio(
                            text=video.text_content,
                            voice_id=voice_id,
                            user_id=user_id,
                            internal_voice_data=internal_data
                        )
                        
                        # Mock handling in case VoiceRouter returns a placeholder in mock mode
                        if settings.MOCK_GPU_SERVICES and audio_path == "mock/audio/placeholder.wav":
                            audio_path = model.video_path
                            
                        video.audio_path = audio_path
                        db.commit()
                    except Exception as e:
                        if settings.MOCK_GPU_SERVICES:
                            logger.warning(f"MOCK: VoiceRouter failed, using video as audio fallback: {e}")
                            audio_path = model.video_path
                            video.audio_path = audio_path
                            db.commit()
                        else:
                            raise e

            logger.info(f"Audio ready: {audio_path}")

            # 4. Submit video synthesis to Face2Face service
            video.message = "Submitting video synthesis..."
            db.commit()

            synthesis_code = f"syn_{uuid.uuid4().hex[:12]}"

            # Determine input references (Path vs URL)
            if settings.STORAGE_TYPE == "s3":
                audio_input_ref = storage.get_url(audio_path)
                video_input_ref = storage.get_url(model.video_path)
            else:
                # Local filesystem fallback (shared volume)
                audio_input_ref = storage.get_absolute_path(audio_path) if hasattr(storage, 'get_absolute_path') else audio_path
                video_input_ref = storage.get_absolute_path(model.video_path) if hasattr(storage, 'get_absolute_path') else model.video_path
            
            if settings.MOCK_GPU_SERVICES:
                logger.info("MOCK: Bypassing real synthesis and simulating success")
                await asyncio.sleep(2)
                
                # Create a mock file in temp
                import tempfile
                import shutil
                with tempfile.NamedTemporaryFile(suffix=".mp4", delete=False) as tmp:
                    # Copy source video content to temp file to simulate render
                    if settings.STORAGE_TYPE == "s3":
                        # Download source to temp
                        data = await storage.download(model.video_path)
                        tmp.write(data)
                    else:
                        # Copy local file
                        src_abs = storage.get_absolute_path(model.video_path)
                        with open(src_abs, "rb") as src:
                            shutil.copyfileobj(src, tmp)
                    tmp_path = tmp.name

                # Upload result to storage (Unified path)
                mock_filename = f"mock_result_{uuid.uuid4().hex[:8]}.mp4"
                result_key = await storage.upload_file(tmp_path, mock_filename, folder=f"users/{user_id}/videos")
                
                # Cleanup temp
                if os.path.exists(tmp_path):
                    os.unlink(tmp_path)

                video.status = "success"
                video.message = "MOCK: Synthesis complete"
                video.progress = 100
                video.file_path = result_key
                video.code = synthesis_code
                db.commit()
                return {"status": "success", "file_path": video.file_path}

            try:
                result = await f2f.submit_video(
                    audio_url=audio_input_ref,
                    video_url=video_input_ref,
                    code=synthesis_code,
                )

                if result.get("code") != 10000:
                    video.status = "failed"
                    video.message = result.get("msg", "Synthesis submission failed")
                    video.code = synthesis_code
                    db.commit()
                    return {"error": video.message}

            except Exception as e:
                video.status = "failed"
                video.message = str(e)
                db.commit()
                return {"error": str(e)}

            video.code = synthesis_code
            video.status = "pending"
            video.message = "Video synthesis in progress..."
            db.commit()

            # 5. Poll for completion
            max_polls = 600
            for i in range(max_polls):
                await asyncio.sleep(2)

                status_res = await f2f.query_status(synthesis_code)
                if status_res.get("code") in (9999, 10002, 10003):
                    video.status = "failed"
                    video.message = status_res.get("msg", "Synthesis failed")
                    db.commit()
                    return {"error": video.message}

                if status_res.get("code") == 10000:
                    data = status_res.get("data", {})
                    if data.get("status") == 1:
                        video.message = data.get("msg", "Processing...")
                        video.progress = data.get("progress", 0)
                        db.commit()
                    elif data.get("status") == 2:
                        raw_result = data.get("result")
                        
                        # Unified storage ingestion: Always use storage abstraction
                        final_key = raw_result
                        
                        # If F2F returned a local path or shared volume path, we ensure it's in our storage
                        if not raw_result.startswith("http") and os.path.exists(raw_result):
                            fname = os.path.basename(raw_result)
                            final_key = await storage.upload_file(raw_result, fname, folder=f"users/{user_id}/videos")
                        
                        video.status = "success"
                        video.message = "Synthesis complete"
                        video.progress = 100
                        video.file_path = final_key
                        db.commit()
                        return {"status": "success", "file_path": video.file_path}
                    elif data.get("status") == 3:
                        video.status = "failed"
                        video.message = data.get("msg", "Synthesis failed")
                        db.commit()
                        return {"error": video.message}

            video.status = "failed"
            video.message = "Synthesis timed out"
            db.commit()
            return {"error": "Timeout"}

        except Exception as e:
            logger.exception(f"Synthesis failed: {e}")
            if 'video' in locals() and video:
                 video.status = "failed"
                 video.message = str(e)
                 db.commit()
            return {"error": str(e)}
        finally:
            await f2f.close()

