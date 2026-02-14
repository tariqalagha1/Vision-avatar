# Duix.Avatar — SaaS Migration Architectural Analysis

## PHASE 1: Full Project Analysis

---

### 1.1 Tech Stack Detection

| Layer | Technology | Details |
|-------|-----------|---------|
| **Desktop Shell** | Electron 33 | Full Electron app with `electron-vite` build tooling |
| **Frontend Framework** | Vue 3.5 | Composition API, SFC components |
| **Build Tool** | Vite 5 + electron-vite 2 | Dev/prod builds for Electron |
| **UI Library** | TDesign Vue Next 1.10 | Component library by Tencent |
| **State Management** | Pinia 2.2 | 3 stores: `app`, `home`, `user` |
| **Routing** | Vue Router 4 | Hash-based history, 3 routes |
| **i18n** | vue-i18n 10 | Chinese/English support |
| **Styling** | Less | Scoped component styles |
| **Database** | better-sqlite3 11.5 | Local SQLite, 4 tables |
| **HTTP Client** | Axios 1.7 | For calling local Docker services |
| **Media Processing** | fluent-ffmpeg 2.1 | Bundled ffmpeg/ffprobe binaries |
| **Logging** | electron-log 5.2 | File + console logging |
| **Auto-Update** | electron-updater 6.1 | Desktop auto-update mechanism |
| **AI Backend Services** | Docker containers | 3 GPU-accelerated Python services |

### 1.2 Architecture Diagram

```mermaid
graph TB
    subgraph Electron App
        R[Vue 3 Renderer<br/>TDesign + Pinia + Router]
        P[Preload Script<br/>IPC Bridge]
        M[Main Process<br/>Node.js Services]
    end

    subgraph Main Process Internals
        M --> H[IPC Handlers<br/>file, app]
        M --> S[Services<br/>model, video, voice, context]
        S --> DAO[DAO Layer<br/>f2f-model, video, voice, context]
        DAO --> DB[(SQLite<br/>better-sqlite3)]
        S --> API[API Layer<br/>axios HTTP calls]
        S --> FF[FFmpeg Util<br/>fluent-ffmpeg]
    end

    subgraph Docker GPU Services
        TTS[fish-speech-ziming<br/>Port 18180<br/>TTS + Voice Clone]
        ASR[fun-asr<br/>Port 10095<br/>Speech Recognition]
        F2F[duix.avatar<br/>Port 8383<br/>Face2Face Video Gen]
    end

    R <-->|IPC| P
    P <-->|IPC| M
    API --> TTS
    API --> F2F
    FF -->|Local ffmpeg binary| FS[Local File System<br/>D:/duix_avatar_data]
    F2F --> FS
    TTS --> FS
```

### 1.3 IPC Usage Analysis

The app uses **two IPC communication patterns**:

**Pattern 1 — Service Handlers** (registered in [`registerHandler()`](src/main/service/index.js:5)):
- `model/addModel`, `model/page`, `model/find`, `model/count`, `model/remove`
- `video/page`, `video/make`, `video/modify`, `video/save`, `video/find`, `video/count`, `video/export`, `video/remove`
- `voice/audition`
- `context/get`, `context/save`

**Pattern 2 — Web Handlers** (registered in [`registerWebHandles()`](src/main/handlers/index.js:8)):
- `file.selectFile`, `file.saveFile`, `file.getVideoInfo`, `file.getAudioInfo`
- `app.minimize`, `app.maximize`, `app.close`, `app.isMaximized`, `app.openLog`

**Total IPC channels: ~19 handlers** — moderate complexity.

### 1.4 File System Dependencies

| Dependency | Path | Purpose |
|-----------|------|---------|
| SQLite DB | `{userData}/biz.db` | Application database |
| Model videos | `D:/duix_avatar_data/face2face/temp` (Win) or `~/duix_avatar_data/face2face/temp` (Linux) | Stored avatar model videos |
| TTS products | Same as model videos path | Generated audio files |
| TTS root | `D:/duix_avatar_data/voice/data` (Win) or `~/duix_avatar_data/voice/data` (Linux) | Voice training data |
| TTS training | `{ttsRoot}/origin_audio/` | Training audio files |
| FFmpeg binaries | `resources/ffmpeg/{platform}/` | Bundled ffmpeg + ffprobe |
| Electron logs | `{userData}/logs/` | Application logs |

**Critical observation:** The file paths are **shared volumes** between the Electron app and Docker containers. The Docker services read/write to the same `duix_avatar_data` directory.

### 1.5 External API Dependencies

| Service | URL | Protocol | Purpose |
|---------|-----|----------|---------|
| Face2Face Video Gen | `http://127.0.0.1:8383/easy/submit` | REST POST | Submit video synthesis jobs |
| Face2Face Status | `http://127.0.0.1:8383/easy/query` | REST GET | Poll video synthesis progress |
| TTS Audio Gen | `http://127.0.0.1:18180/v1/invoke` | REST POST | Generate speech audio |
| TTS Preprocess | `http://127.0.0.1:18180/v1/preprocess_and_tran` | REST POST | Voice clone training |
| ASR | `localhost:10095` | Unknown/WebSocket | Speech recognition (not directly used in code) |

All services are **localhost-only**, running in Docker containers with **NVIDIA GPU requirements**.

### 1.6 Database Schema

4 tables in SQLite via [`sql.js`](src/main/db/sql.js:1):

| Table | Columns | Purpose |
|-------|---------|---------|
| `context` | id, key, val | Key-value config store |
| `f2f_model` | id, name, video_path, audio_path, voice_id, created_at | Avatar model registry |
| `video` | id, file_path, status, message, model_id, audio_path, param, code, created_at, progress, name, duration, text_content, voice_id | Video synthesis jobs + results |
| `voice` | id, origin_audio_path, lang, asr_format_audio_url, reference_audio_text, created_at | Voice clone profiles |

Schema is simple with **no foreign key constraints**, **no indexes**, and **SQL injection vulnerabilities** in the DAO layer (string interpolation in queries).

### 1.7 Authentication Logic

**Minimal/Stub only.** The [`user.js`](src/renderer/src/stores/user.js:1) store has `token`, `userInfo`, `isLogined`, and `loginGuard()` but there is **no actual authentication backend**. The [`app.js`](src/renderer/src/stores/app.js:1) store has a `showAppLogin` flag. This is placeholder infrastructure — the app currently operates as a **single-user local tool** with no real auth.

### 1.8 Project Classification

| Attribute | Classification |
|-----------|---------------|
| **Project Type** | AI Media Tool — Desktop avatar cloning and video synthesis |
| **Primary Function** | Clone human appearance/voice from video, generate AI-driven avatar videos |
| **Complexity Level** | **Moderate-to-Enterprise** — Simple UI but complex GPU-dependent AI pipeline |
| **User Model** | Single-user, fully offline |
| **Compute Model** | GPU-intensive, long-running async jobs |

---

## PHASE 2: Strategic SaaS Migration Options

---

### Option A — Keep Node Stack, Convert to Web + Express Backend

**Description:** Strip Electron shell, serve Vue frontend via web server, replace IPC with Express REST API, keep SQLite or migrate to PostgreSQL.

| Aspect | Assessment |
|--------|-----------|
| **Pros** | Minimal frontend rewrite; reuse all Vue components; familiar JS stack; fastest initial migration |
| **Cons** | Node.js not ideal for GPU job orchestration; `better-sqlite3` not suitable for multi-user; `fluent-ffmpeg` works but adds complexity; no native async job queue |
| **Migration Complexity** | Medium |
| **Long-term Scalability** | Low-Medium — Node struggles with heavy compute orchestration at scale |
| **Technical Debt Risk** | Medium — will accumulate workarounds for job queuing, file management, GPU orchestration |

### Option B — Convert Backend to Python with FastAPI

**Description:** Rewrite entire backend in Python/FastAPI. Serve Vue frontend separately. Python backend handles DB, job orchestration, and communicates with GPU Docker services.

| Aspect | Assessment |
|--------|-----------|
| **Pros** | Python is native to AI/ML ecosystem; FastAPI has excellent async support; natural fit for GPU service orchestration; Celery/Redis for job queues; better library ecosystem for media processing |
| **Cons** | Full backend rewrite required; team needs Python expertise; two language stacks to maintain |
| **Migration Complexity** | Medium-High |
| **Long-term Scalability** | High — Python + FastAPI + Celery scales well for AI workloads |
| **Technical Debt Risk** | Low — clean architecture from the start |

### Option C — Hybrid: Vue Frontend + Python FastAPI Backend

**Description:** Keep Vue 3 frontend nearly as-is, build new Python FastAPI backend, connect via REST API. Frontend deployed as SPA, backend as containerized service.

| Aspect | Assessment |
|--------|-----------|
| **Pros** | Preserves all frontend investment; Python backend is ideal for AI orchestration; clean separation of concerns; each layer can scale independently; Vue frontend can be deployed to CDN |
| **Cons** | Requires building REST API layer from scratch; need to handle file uploads via HTTP instead of local FS; CORS configuration needed |
| **Migration Complexity** | Medium |
| **Long-term Scalability** | High — best of both worlds |
| **Technical Debt Risk** | Low — clean separation prevents coupling |

### Option D — Full Rewrite

**Description:** Rebuild everything from scratch — new frontend framework, new backend, new architecture.

| Aspect | Assessment |
|--------|-----------|
| **Pros** | Opportunity for ideal architecture; can adopt Next.js/Nuxt or other modern frameworks |
| **Cons** | Extremely expensive; throws away working Vue components and UI; no business justification given the moderate UI complexity |
| **Migration Complexity** | Very High |
| **Long-term Scalability** | High — but at enormous cost |
| **Technical Debt Risk** | Low — but opportunity cost is massive |

### Option E — Not Suitable for SaaS

**Description:** The project cannot or should not be converted to SaaS.

| Aspect | Assessment |
|--------|-----------|
| **Evaluation** | **Rejected.** While the app has GPU dependencies, these are already containerized in Docker. The core workflow — upload video, clone voice, generate avatar video — is a classic SaaS pattern. The main challenge is GPU compute cost, not architectural impossibility. |

---

## PHASE 3: Decision Output

---

### Recommended Option: **Option C — Hybrid: Vue 3 SPA Frontend + Python FastAPI Backend**

### 3.1 Recommended Architecture

```mermaid
graph TB
    subgraph Client Layer
        SPA[Vue 3 SPA<br/>TDesign + Pinia + Router<br/>Deployed to CDN/Vercel]
    end

    subgraph API Gateway
        NG[Nginx / Traefik<br/>Reverse Proxy + SSL]
    end

    subgraph Backend Services
        API[FastAPI Backend<br/>REST API + WebSocket<br/>Auth + Job Management]
        CL[Celery Workers<br/>GPU Job Orchestration]
        RD[(Redis<br/>Job Queue + Cache)]
        PG[(PostgreSQL<br/>Multi-tenant DB)]
        S3[Object Storage<br/>S3/MinIO<br/>Video + Audio Files]
    end

    subgraph GPU Services - Existing Docker
        TTS[fish-speech-ziming<br/>TTS + Voice Clone]
        ASR[fun-asr<br/>Speech Recognition]
        F2F[duix.avatar<br/>Face2Face Video Gen]
    end

    SPA <-->|HTTPS REST + WebSocket| NG
    NG --> API
    API --> PG
    API --> RD
    API --> S3
    RD --> CL
    CL --> TTS
    CL --> F2F
    CL --> ASR
    CL --> S3
```

### 3.2 Justification

1. **Frontend preservation:** The Vue 3 frontend is well-structured with ~15 components, Pinia stores, i18n, and TDesign UI. Rewriting it would waste significant effort. The IPC calls in [`api/index.js`](src/renderer/src/api/index.js:1) can be trivially replaced with `axios` HTTP calls to the new REST API — the function signatures are already clean.

2. **Python backend is the natural fit:** The existing GPU services are all Python-based Docker containers. A Python FastAPI backend can:
   - Natively orchestrate GPU jobs via Celery + Redis
   - Use SQLAlchemy/Alembic for proper multi-tenant database management
   - Handle file uploads and object storage integration
   - Provide WebSocket support for real-time job progress (replacing the current polling in [`loopPending()`](src/main/service/video.js:162))

3. **The Electron main process is thin:** The entire backend logic is ~500 lines across 5 service files + 4 DAO files. The business logic is straightforward CRUD + job submission + status polling. This is a manageable rewrite scope.

4. **Docker services are already decoupled:** The GPU services communicate via HTTP REST APIs. They don't need any modification — the new Python backend simply calls the same endpoints that the Electron main process currently calls.

5. **File system to object storage is a clean migration:** Currently files are shared via Docker volume mounts. In SaaS, files would flow through object storage (S3/MinIO), which the GPU Docker services can also mount.

### 3.3 Migration Difficulty Level

**Medium** — The backend is a rewrite but the scope is small (~500 lines of business logic). The frontend requires adapter changes only (IPC → HTTP). The GPU services remain untouched.

### 3.4 Risks

| Risk | Severity | Mitigation |
|------|----------|------------|
| GPU compute cost per user | High | Implement job queuing, usage quotas, tiered pricing; consider shared GPU pools |
| File storage costs at scale | Medium | Use object storage with lifecycle policies; compress outputs; set retention limits |
| Video synthesis latency | Medium | WebSocket progress updates; async job UX patterns; user expectations management |
| Multi-tenant data isolation | Medium | PostgreSQL row-level security; tenant-scoped object storage prefixes |
| GPU service scaling | High | Kubernetes with GPU node pools; or managed GPU cloud services; horizontal scaling of workers |
| Voice/face data privacy | High | Encryption at rest; tenant isolation; GDPR compliance; data retention policies |
| FFmpeg dependency in backend | Low | Use server-side ffmpeg in Docker; or Python `ffmpeg-python` library |
| SQL injection in current DAO layer | Low | Eliminated by rewrite with SQLAlchemy parameterized queries |

### 3.5 Suggested Folder Structure

```
duix-avatar-saas/
├── frontend/                          # Vue 3 SPA
│   ├── src/
│   │   ├── api/                       # HTTP API client (replaces IPC calls)
│   │   ├── assets/                    # Existing assets
│   │   ├── components/                # Existing Vue components
│   │   ├── composables/               # Shared composition functions
│   │   ├── i18n/                      # Existing i18n config
│   │   ├── router/                    # Vue Router (switch to web history)
│   │   ├── stores/                    # Pinia stores (add auth store)
│   │   ├── views/                     # Existing views
│   │   ├── App.vue
│   │   └── main.js
│   ├── public/
│   ├── index.html
│   ├── vite.config.js                 # Standard Vite (not electron-vite)
│   └── package.json
│
├── backend/                           # Python FastAPI
│   ├── app/
│   │   ├── api/
│   │   │   ├── v1/
│   │   │   │   ├── auth.py            # JWT authentication endpoints
│   │   │   │   ├── models.py          # Avatar model CRUD endpoints
│   │   │   │   ├── videos.py          # Video synthesis endpoints
│   │   │   │   ├── voices.py          # Voice clone endpoints
│   │   │   │   └── users.py           # User management endpoints
│   │   │   └── deps.py                # Dependency injection
│   │   ├── core/
│   │   │   ├── config.py              # App configuration
│   │   │   ├── security.py            # Auth + JWT logic
│   │   │   └── storage.py             # S3/MinIO abstraction
│   │   ├── db/
│   │   │   ├── base.py                # SQLAlchemy base
│   │   │   ├── session.py             # DB session management
│   │   │   └── migrations/            # Alembic migrations
│   │   ├── models/                    # SQLAlchemy ORM models
│   │   │   ├── user.py
│   │   │   ├── avatar_model.py
│   │   │   ├── video.py
│   │   │   └── voice.py
│   │   ├── schemas/                   # Pydantic request/response schemas
│   │   ├── services/                  # Business logic
│   │   │   ├── model_service.py       # Avatar model management
│   │   │   ├── video_service.py       # Video synthesis orchestration
│   │   │   ├── voice_service.py       # Voice cloning logic
│   │   │   └── media_service.py       # FFmpeg operations
│   │   ├── tasks/                     # Celery async tasks
│   │   │   ├── video_tasks.py         # Video synthesis workers
│   │   │   └── voice_tasks.py         # Voice training workers
│   │   ├── clients/                   # External service clients
│   │   │   ├── f2f_client.py          # Face2Face API client
│   │   │   └── tts_client.py          # TTS API client
│   │   └── main.py                    # FastAPI app entry
│   ├── requirements.txt
│   ├── Dockerfile
│   └── alembic.ini
│
├── deploy/
│   ├── docker-compose.yml             # Full stack compose
│   ├── docker-compose.gpu.yml         # GPU services (existing)
│   ├── nginx/
│   │   └── nginx.conf                 # Reverse proxy config
│   └── k8s/                           # Kubernetes manifests (future)
│
├── docs/
│   └── api.md                         # API documentation
│
└── README.md
```

### 3.6 Deployment Model

| Component | Deployment | Justification |
|-----------|-----------|---------------|
| **Vue 3 Frontend** | Vercel / Cloudflare Pages / Nginx static | SPA with no server-side rendering needed; CDN for global performance |
| **FastAPI Backend** | Docker on cloud VM / Kubernetes | Needs to be close to GPU services; containerized for consistency |
| **PostgreSQL** | Managed service (RDS/Cloud SQL) or Docker | Multi-tenant data; managed for reliability |
| **Redis** | Managed service (ElastiCache) or Docker | Job queue + caching; managed for HA |
| **Object Storage** | S3 / MinIO | Video and audio file storage; scalable and cost-effective |
| **GPU Services** | Docker on GPU VMs / Kubernetes GPU nodes | Existing containers unchanged; scale horizontally |
| **Celery Workers** | Docker on GPU VMs | Co-located with GPU services for file access |

**Recommended initial deployment:** Docker Compose on a single GPU server for MVP, then migrate to Kubernetes with GPU node pools for production scale.

### 3.7 Multi-User Readiness Assessment

| Capability | Current State | SaaS Requirement | Migration Effort |
|-----------|--------------|-------------------|-----------------|
| **Authentication** | Stub only — no real auth | JWT + OAuth2 | Build from scratch in FastAPI |
| **Authorization** | None | Role-based access control | Build from scratch |
| **Data Isolation** | Single SQLite file | Per-tenant row isolation in PostgreSQL | Schema redesign with `tenant_id` |
| **File Isolation** | Shared local directory | Per-tenant S3 prefixes | Storage abstraction layer |
| **Concurrent Jobs** | Sequential polling loop | Celery distributed queue | Replace polling with task queue |
| **Session Management** | Electron window state | JWT tokens + refresh | Standard web auth pattern |
| **Rate Limiting** | None | Per-user/tier API limits | FastAPI middleware |
| **Billing Integration** | None | Usage tracking + payment | New subsystem needed |
| **Admin Dashboard** | None | User/job management | New frontend views needed |

---

## Summary

The Duix.Avatar project is a well-structured Electron desktop app with a thin Node.js backend (~500 LOC of business logic) wrapping GPU-accelerated Docker services. The Vue 3 frontend is clean and reusable. The GPU services are already containerized and API-driven.

**Option C (Vue 3 SPA + Python FastAPI)** is the optimal migration path because:
- It preserves the entire frontend investment
- Python is the natural language for AI/GPU workload orchestration
- The backend rewrite scope is small and well-defined
- The existing Docker GPU services require zero modification
- It provides the cleanest path to multi-tenancy and horizontal scaling

The primary challenges are not architectural but operational: **GPU compute cost management**, **multi-tenant data isolation**, and **building proper authentication/authorization** from scratch.
