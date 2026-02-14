# 🔍 Architectural Diagnosis: Video Processing Pipeline Migration

## Executive Summary

**Status**: ⚠️ **CRITICAL COMPONENTS MISSING**

The video processing (avatar creation) workflow has been **partially migrated** from Electron to SaaS, but **critical activation points are missing**, preventing the system from functioning end-to-end.

---

## PHASE 1: Old System (Electron) Architecture

### Complete Avatar Creation Pipeline

```
┌─────────────────────────────────────────────────────────────────┐
│                    ELECTRON ARCHITECTURE                         │
└─────────────────────────────────────────────────────────────────┘

Frontend (Vue Renderer)
    ↓ [IPC: model/addModel]
Main Process Handler (src/main/service/model.js)
    ↓ 1. Copy video to local storage
    ↓ 2. Convert to H.264 (ffmpeg)
    ↓ 3. Extract audio (ffmpeg)
    ↓ 4. Train voice model (TTS API)
    ↓ 5. Insert to SQLite DB
    ↓ [Returns model ID]
Frontend receives model ID
```

### Complete Video Synthesis Pipeline

```
Frontend (Vue Renderer)
    ↓ [IPC: video/save] - Create draft
Main Process Handler (src/main/service/video.js)
    ↓ Insert video record (status: 'draft')
    ↓ [Returns video ID]
Frontend
    ↓ [IPC: video/make] - Trigger synthesis
Main Process Handler
    ↓ Update status to 'waiting'
    ↓ [Background interval picks it up]
Interval Loop (src/main/interval/interval.js)
    ↓ loopPending() runs every 2 seconds
    ↓ Finds first 'waiting' video
    ↓ Calls synthesisVideo()
Synthesis Process (src/main/service/video.js)
    ↓ 1. Update status to 'pending'
    ↓ 2. Load video, model, voice from SQLite
    ↓ 3. Generate audio (TTS API) OR use uploaded audio
    ↓ 4. Submit to F2F service (POST /submit)
    ↓ 5. Get task code
    ↓ 6. Update DB with code
Polling Loop (loopPending continues)
    ↓ Every 2 seconds: GET /query?code=XXX
    ↓ Check status: 1=processing, 2=success, 3=failed
    ↓ Update progress in DB
    ↓ When status=2: Save file_path, update status='success'
Frontend
    ↓ Polls video list endpoint
    ↓ Displays progress/result
```

### Key Components

| Component | Location | Purpose |
|-----------|----------|---------|
| **IPC Handlers** | `src/main/service/*.js` | Bridge between renderer and main process |
| **SQLite DB** | `src/main/db/index.js` | Local database (f2f_model, video, voice tables) |
| **DAO Layer** | `src/main/dao/*.js` | Database access (insert, select, update) |
| **Service Layer** | `src/main/service/*.js` | Business logic |
| **API Clients** | `src/main/api/*.js` | HTTP calls to TTS/F2F services |
| **FFmpeg Utils** | `src/main/util/ffmpeg.js` | Video/audio processing |
| **Interval Loop** | `src/main/interval/interval.js` | Background polling (loopPending) |
| **Local Storage** | `assetPath.model` | File system storage |

### Required Environment

```javascript
// src/main/config/config.js
assetPath: {
  model: path.join(app.getPath('userData'), 'model'),
  ttsRoot: path.join(app.getPath('userData'), 'tts'),
  ttsTrain: path.join(app.getPath('userData'), 'tts', 'train'),
  ttsProduct: path.join(app.getPath('userData'), 'tts', 'product')
}

serviceUrl: {
  face2face: 'http://localhost:8383/easy',
  tts: 'http://localhost:18180'
}
```

### Database Schema (SQLite)

```sql
-- f2f_model table
CREATE TABLE f2f_model (
  id INTEGER PRIMARY KEY,
  name TEXT,
  video_path TEXT,  -- Relative path
  audio_path TEXT,  -- Relative path
  voice_id INTEGER,
  created_at DATETIME
);

-- video table
CREATE TABLE video (
  id INTEGER PRIMARY KEY,
  name TEXT,
  model_id INTEGER,
  text_content TEXT,
  voice_id INTEGER,
  audio_path TEXT,
  file_path TEXT,
  status TEXT,  -- draft, waiting, pending, success, failed
  message TEXT,
  progress INTEGER,
  code TEXT,  -- F2F task code
  param TEXT,  -- JSON
  duration INTEGER,
  created_at DATETIME
);

-- voice table
CREATE TABLE voice (
  id INTEGER PRIMARY KEY,
  name TEXT,
  asr_format_audio_url TEXT,
  reference_audio_text TEXT,
  created_at DATETIME
);
```

### State Transitions

```
Avatar Model:
  [Upload] → [Processing] → [Ready]

Video Synthesis:
  draft → waiting → pending → success/failed
           ↑         ↑
           |         |
      (user clicks) (interval picks up)
```

---

## PHASE 2: New System (SaaS) Architecture

### Current Implementation

```
┌─────────────────────────────────────────────────────────────────┐
│                      SAAS ARCHITECTURE                           │
└─────────────────────────────────────────────────────────────────┘

Frontend (Vue SPA)
    ↓ [HTTP POST /api/v1/models/]
Backend API (FastAPI)
    ↓ Upload video to storage
    ↓ Create AvatarModel record (PostgreSQL)
    ↓ Dispatch Celery task: train_voice_model.delay()
    ↓ [Returns model immediately]
Celery Worker
    ↓ Extract audio (ffmpeg)
    ↓ Call TTS API to train voice
    ↓ Update model.voice_id
    ↓ [Background, async]

Frontend
    ↓ [HTTP POST /api/v1/videos/] - Create draft
Backend API
    ↓ Create Video record (status: 'draft')
    ↓ [Returns video]
Frontend
    ↓ [HTTP POST /api/v1/videos/{id}/synthesize]
Backend API
    ↓ Update status to 'waiting'
    ↓ Dispatch Celery task: synthesize_video.delay()
    ↓ [Returns immediately]
Celery Worker (backend/app/tasks/video_tasks.py)
    ↓ 1. Load video, model, voice from PostgreSQL
    ↓ 2. Generate audio (TTS) OR use uploaded
    ↓ 3. Submit to F2F service
    ↓ 4. Poll for completion (blocking, in worker)
    ↓ 5. Update DB with result
    ↓ [Task completes]
Frontend
    ↓ Polls GET /api/v1/videos/{id}
    ↓ Displays progress/result
```

### Architecture Comparison

| Aspect | Electron | SaaS | Status |
|--------|----------|------|--------|
| **Frontend-Backend Bridge** | IPC (Electron) | HTTP REST API | ✅ Migrated |
| **Database** | SQLite (local) | PostgreSQL (server) | ✅ Migrated |
| **File Storage** | Local filesystem | Local/S3 storage layer | ✅ Migrated |
| **Background Processing** | Interval loop (2s polling) | Celery workers | ✅ Migrated |
| **Video Processing** | Synchronous in main process | Async in Celery worker | ✅ Migrated |
| **Status Polling** | Frontend polls IPC | Frontend polls HTTP | ✅ Migrated |
| **Authentication** | None (local app) | JWT tokens | ✅ Added |
| **Multi-tenancy** | Single user | Multi-user with owner_id | ✅ Added |

---

## PHASE 3: Missing Activation Points

### 🔴 CRITICAL: Missing Client Libraries

**Location**: `backend/app/tasks/video_tasks.py` imports non-existent modules:

```python
from app.clients.f2f_client import F2FClient  # ❌ DOES NOT EXIST
from app.clients.tts_client import TTSClient  # ❌ DOES NOT EXIST
```

**Impact**: **Video synthesis will crash immediately** when Celery worker tries to execute the task.

**Required**: Create these client modules to wrap the GPU service APIs.

---

### 🔴 CRITICAL: Missing Celery Configuration

**File**: `backend/app/tasks/celery_app.py` - **NOT FOUND**

**Impact**: Celery workers cannot start. No background processing possible.

**Required**: 
```python
# backend/app/tasks/celery_app.py
from celery import Celery
from app.core.config import settings

celery_app = Celery(
    "duix_avatar",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
)

celery_app.autodiscover_tasks(["app.tasks"])
```

---

### 🟡 WARNING: Storage Path Mismatch

**Issue**: F2F service expects file paths it can access, but storage layer returns relative paths.

**Current**:
```python
# backend/app/tasks/video_tasks.py:116
result = _run_async(f2f.submit_video(
    audio_url=audio_path,  # e.g., "users/1/audio/abc123.wav"
    video_url=model.video_path,  # e.g., "users/1/models/xyz789.mp4"
    code=synthesis_code,
))
```

**Problem**: F2F service running in Docker needs **absolute paths** or **mounted volume paths**.

**Solution**: Either:
1. Mount storage directory to F2F container at same path
2. Convert to absolute paths before calling F2F
3. Use HTTP URLs if F2F supports downloading files

---

### 🟡 WARNING: Missing WebSocket for Real-time Updates

**Current**: Frontend must poll `/api/v1/videos/{id}` repeatedly to check status.

**Better**: WebSocket connection for real-time progress updates.

**File**: `backend/app/api/v1/ws.py` exists but may not be fully implemented.

---

### 🟢 VERIFIED: Working Components

| Component | Status | Notes |
|-----------|--------|-------|
| User Authentication | ✅ Working | JWT-based, tested |
| Avatar Model Upload | ✅ Working | File upload, storage, DB insert |
| Video CRUD | ✅ Working | Create, read, update, delete |
| Storage Layer | ✅ Working | Local storage with HTTP serving |
| Database Schema | ✅ Working | PostgreSQL with proper relationships |
| API Documentation | ✅ Working | FastAPI auto-docs at /docs |

---

## PHASE 4: Activation Checklist

### 🔴 BLOCKING ISSUES (Must Fix Before Testing)

- [ ] **Create F2F Client** (`backend/app/clients/f2f_client.py`)
  ```python
  class F2FClient:
      async def submit_video(audio_url, video_url, code):
          # POST to F2F_SERVICE_URL/submit
      async def query_status(code):
          # GET from F2F_SERVICE_URL/query?code=XXX
  ```

- [ ] **Create TTS Client** (`backend/app/clients/tts_client.py`)
  ```python
  class TTSClient:
      async def generate_audio(text, reference_audio, reference_text):
          # POST to TTS_SERVICE_URL/v1/invoke
      async def train_voice(audio_path, language):
          # POST to TTS_SERVICE_URL/v1/preprocess_and_tran
  ```

- [ ] **Create Celery App** (`backend/app/tasks/celery_app.py`)
  - Configure broker (Redis)
  - Configure result backend
  - Auto-discover tasks

- [ ] **Fix Storage Path Resolution**
  - Ensure F2F service can access files
  - Either mount volumes or use absolute paths
  - Test file accessibility from GPU container

- [ ] **Start Celery Worker**
  ```bash
  celery -A app.tasks.celery_app worker --loglevel=info
  ```

### 🟡 RECOMMENDED IMPROVEMENTS

- [ ] **Add WebSocket Support**
  - Real-time progress updates
  - Reduce polling overhead
  - Better UX

- [ ] **Add Video Duration Calculation**
  - Use ffprobe after synthesis
  - Store in `video.duration` field

- [ ] **Add Queue Management**
  - Show queue position for waiting videos
  - Estimate wait time

- [ ] **Add Retry Logic**
  - Auto-retry failed syntheses
  - Exponential backoff

- [ ] **Add Monitoring**
  - Celery Flower for task monitoring
  - Prometheus metrics
  - Error alerting

### 🟢 OPTIONAL ENHANCEMENTS

- [ ] **Batch Processing**
  - Process multiple videos in parallel
  - GPU utilization optimization

- [ ] **Progress Streaming**
  - Stream F2F progress to frontend
  - Show detailed synthesis steps

- [ ] **Video Preview**
  - Generate thumbnail from model video
  - Show preview before synthesis

- [ ] **Cost Tracking**
  - Track GPU usage per user
  - Billing integration

---

## Detailed Component Analysis

### 1. Avatar Model Creation

#### Electron Flow:
```javascript
// src/main/service/model.js:19
async function addModel(modelName, videoPath) {
  // 1. Copy video to local storage
  const modelPath = path.join(assetPath.model, modelFileName)
  await toH264(videoPath, modelPath)
  
  // 2. Extract audio
  const audioPath = path.join(assetPath.ttsTrain, modelFileName.replace(extname, '.wav'))
  await extractAudio(modelPath, audioPath)
  
  // 3. Train voice
  const voiceId = await trainVoice(relativeAudioPath, 'zh')
  
  // 4. Insert to DB
  const id = insert({ modelName, videoPath: relativeModelPath, audioPath: relativeAudioPath, voiceId })
  return id
}
```

#### SaaS Flow:
```python
# backend/app/api/v1/models.py:22
@router.post("/")
async def create_model(name, video, db, current_user):
    # 1. Upload to storage
    video_path = await storage.upload(video.file, video.filename, folder=f"users/{current_user.id}/models")
    
    # 2. Create DB record
    model = AvatarModel(name=name, video_path=video_path, owner_id=current_user.id)
    db.add(model)
    await db.commit()
    
    # 3. Trigger async voice training
    train_voice_model.delay(model.id, current_user.id)
    
    return model
```

**Status**: ✅ **WORKING** (with fixes applied)

**Differences**:
- Electron: Synchronous, blocks until complete
- SaaS: Asynchronous, returns immediately
- SaaS: Better UX (no blocking), but requires status polling

---

### 2. Video Synthesis

#### Electron Flow:
```javascript
// User clicks "Make Video"
makeVideo(videoId) {
  update({ id: videoId, status: 'waiting' })
}

// Background interval (every 2s)
loopPending() {
  const video = findFirstByStatus('waiting')
  if (video) synthesisVideo(video.id)
  
  // Also check pending videos
  const pending = findFirstByStatus('pending')
  if (pending) {
    const status = await getVideoStatus(pending.code)
    // Update DB based on status
  }
  
  setTimeout(loopPending, 2000)
}
```

#### SaaS Flow:
```python
# User clicks "Make Video"
@router.post("/{video_id}/synthesize")
async def make_video(video_id, db, current_user):
    video.status = "waiting"
    await db.commit()
    
    # Dispatch to Celery
    task = synthesize_video.delay(video.id, current_user.id)
    video.celery_task_id = task.id
    await db.commit()
    
    return video

# Celery worker
@shared_task
def synthesize_video(video_id, user_id):
    # 1. Generate audio
    # 2. Submit to F2F
    # 3. Poll for completion (blocking in worker)
    # 4. Update DB
```

**Status**: ⚠️ **PARTIALLY WORKING**

**Issues**:
- ❌ F2FClient not implemented
- ❌ TTSClient not implemented
- ❌ Celery app not configured
- ✅ API endpoints exist
- ✅ Database schema correct
- ✅ Task structure correct

---

### 3. External Service Integration

#### F2F Service (Face2Face Video Generation)

**Electron**:
```javascript
// src/main/api/f2f.js
export function makeVideo(param) {
  return request.post(`${serviceUrl.face2face}/submit`, param)
}

export function getVideoStatus(taskCode) {
  return request.get(`${serviceUrl.face2face}/query?code=${taskCode}`)
}
```

**SaaS**: ❌ **MISSING**

**Required**:
```python
# backend/app/clients/f2f_client.py
import httpx
from loguru import logger

class F2FClient:
    def __init__(self, base_url: str):
        self.base_url = base_url
        self.client = httpx.AsyncClient(timeout=30.0)
    
    async def submit_video(
        self,
        audio_url: str,
        video_url: str,
        code: str,
        chaofen: int = 0,
        watermark_switch: int = 0,
        pn: int = 1
    ):
        """Submit video synthesis job to F2F service."""
        payload = {
            "audio_url": audio_url,
            "video_url": video_url,
            "code": code,
            "chaofen": chaofen,
            "watermark_switch": watermark_switch,
            "pn": pn
        }
        response = await self.client.post(f"{self.base_url}/submit", json=payload)
        return response.json()
    
    async def query_status(self, code: str):
        """Query synthesis job status."""
        response = await self.client.get(f"{self.base_url}/query", params={"code": code})
        return response.json()
```

#### TTS Service (Text-to-Speech)

**Electron**:
```javascript
// src/main/api/tts.js
export function makeAudio(param) {
  return request.post(`${serviceUrl.tts}/v1/invoke`, param, {
    responseType: 'arraybuffer'
  })
}

export function preprocessAndTran(param) {
  return request.post(`${serviceUrl.tts}/v1/preprocess_and_tran`, param)
}
```

**SaaS**: ❌ **MISSING**

**Required**:
```python
# backend/app/clients/tts_client.py
import httpx
from loguru import logger

class TTSClient:
    def __init__(self, base_url: str):
        self.base_url = base_url
        self.client = httpx.AsyncClient(timeout=60.0)
    
    async def generate_audio(
        self,
        text: str,
        reference_audio: str,
        reference_text: str,
        language: str = "zh"
    ) -> bytes:
        """Generate audio from text using voice cloning."""
        payload = {
            "text": text,
            "reference_audio": reference_audio,
            "reference_text": reference_text,
            "language": language
        }
        response = await self.client.post(
            f"{self.base_url}/v1/invoke",
            json=payload
        )
        return response.content  # Audio bytes
    
    async def train_voice(
        self,
        audio_path: str,
        language: str = "zh"
    ):
        """Train a voice model from audio file."""
        payload = {
            "audio_path": audio_path,
            "language": language
        }
        response = await self.client.post(
            f"{self.base_url}/v1/preprocess_and_tran",
            json=payload
        )
        return response.json()
```

---

## Environment Variables Comparison

### Electron
```javascript
// Hardcoded in config
serviceUrl: {
  face2face: 'http://localhost:8383/easy',
  tts: 'http://localhost:18180'
}
```

### SaaS
```env
# backend/.env
F2F_SERVICE_URL=http://localhost:8383/easy
TTS_SERVICE_URL=http://localhost:18180
CELERY_BROKER_URL=redis://localhost:6379/1
CELERY_RESULT_BACKEND=redis://localhost:6379/2
```

**Status**: ✅ **CONFIGURED**

---

## Deployment Readiness Matrix

| Component | Development | Staging | Production | Notes |
|-----------|-------------|---------|------------|-------|
| **Backend API** | ✅ Ready | ✅ Ready | ✅ Ready | FastAPI with docs |
| **Frontend** | ✅ Ready | ✅ Ready | ✅ Ready | Vue SPA |
| **Database** | ✅ Ready | ✅ Ready | ✅ Ready | PostgreSQL |
| **Storage** | ✅ Local | ⚠️ Need S3 | ❌ Must use S3 | File serving |
| **Celery Worker** | ❌ Missing | ❌ Missing | ❌ Missing | No celery_app.py |
| **F2F Client** | ❌ Missing | ❌ Missing | ❌ Missing | Critical |
| **TTS Client** | ❌ Missing | ❌ Missing | ❌ Missing | Critical |
| **Redis** | ✅ Ready | ✅ Ready | ✅ Ready | For Celery |
| **GPU Services** | ⚠️ Local | ⚠️ Need setup | ❌ Need setup | F2F/TTS containers |
| **Monitoring** | ❌ None | ❌ None | ❌ None | Need Flower/Prometheus |

---

## Conclusion

### Summary

The migration from Electron to SaaS is **80% complete**, but the **critical 20%** (GPU service integration and background workers) is **missing**, making the system **non-functional** for video synthesis.

### Immediate Actions Required

1. **Create F2F Client** (2-4 hours)
2. **Create TTS Client** (2-4 hours)
3. **Create Celery App Configuration** (1 hour)
4. **Test End-to-End Flow** (4-8 hours)
5. **Fix Storage Path Issues** (2-4 hours)

**Total Estimated Time**: 11-21 hours of development work

### Risk Assessment

| Risk | Severity | Mitigation |
|------|----------|------------|
| GPU services unreachable from workers | 🔴 HIGH | Test network connectivity, use Docker networking |
| Storage paths incompatible with F2F | 🔴 HIGH | Mount volumes correctly, test file access |
| Celery worker crashes | 🟡 MEDIUM | Add error handling, retry logic |
| Performance bottleneck | 🟡 MEDIUM | Scale workers horizontally |
| Cost overruns | 🟢 LOW | Monitor GPU usage, set quotas |

### Success Criteria

- [ ] User can upload video and create avatar model
- [ ] Voice training completes successfully
- [ ] User can create video synthesis job
- [ ] Video synthesis completes end-to-end
- [ ] User can download synthesized video
- [ ] Progress updates work in real-time
- [ ] System handles concurrent users
- [ ] Error handling works correctly
- [ ] All tests pass

---

**Document Version**: 1.0  
**Last Updated**: 2026-02-14  
**Status**: 🔴 CRITICAL ISSUES IDENTIFIED
