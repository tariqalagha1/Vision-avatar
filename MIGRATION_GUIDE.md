# Duix Avatar — SaaS Migration Guide

## Overview

This guide documents the migration from the original **Electron desktop app** to a **SaaS web application** using:
- **Frontend:** Vue 3 SPA (Vite + TDesign + Pinia)
- **Backend:** Python FastAPI + Celery + PostgreSQL + Redis
- **GPU Services:** Unchanged Docker containers (face2face, TTS, ASR)

## Architecture

```
┌─────────────────┐     ┌──────────────────┐     ┌─────────────────┐
│   Vue 3 SPA     │────▶│  FastAPI Backend  │────▶│  GPU Services   │
│   (frontend/)   │     │   (backend/)      │     │  (Docker)       │
│   Port 3000     │     │   Port 8000       │     │  Ports 8383,    │
│                 │     │                   │     │  18180, 10095   │
└─────────────────┘     └──────┬───────┬────┘     └─────────────────┘
                               │       │
                        ┌──────┘       └──────┐
                        ▼                     ▼
                 ┌──────────────┐     ┌──────────────┐
                 │  PostgreSQL  │     │    Redis      │
                 │  Port 5432   │     │  Port 6379    │
                 └──────────────┘     └──────────────┘
```

## Quick Start (Development)

### Prerequisites
- Docker & Docker Compose
- Node.js 18+
- Python 3.12+
- NVIDIA GPU + drivers (for GPU services)

### 1. Start Infrastructure

```bash
cd backend
docker-compose up -d postgres redis
```

### 2. Start Backend

```bash
cd backend
cp .env.example .env
# Edit .env with your settings

python -m venv venv
source venv/bin/activate  # or `venv\Scripts\activate` on Windows
pip install -r requirements.txt

# Run database migrations
alembic upgrade head

# Start the API server
uvicorn app.main:app --reload --port 8000
```

### 3. Start Celery Worker

```bash
cd backend
source venv/bin/activate
celery -A app.tasks.celery_app worker --loglevel=info --queues=gpu --concurrency=1
```

### 4. Start Frontend

```bash
cd frontend
npm install
npm run dev
```

The app will be available at `http://localhost:5173`

### 5. Start GPU Services (when ready for video synthesis)

```bash
cd backend
docker-compose up -d duix-avatar-tts duix-avatar-asr duix-avatar-gen-video
```

## Production Deployment

```bash
cd backend
docker-compose up -d --build
```

This starts all services:
- **PostgreSQL** (port 5432)
- **Redis** (port 6379)
- **FastAPI Backend** (port 8000)
- **Celery Worker** (GPU queue)
- **Vue Frontend** via Nginx (port 3000)
- **GPU Services** (ports 8383, 18180, 10095)

## Migration Map

### IPC → REST API Mapping

| Electron IPC Channel | HTTP Endpoint | Method |
|---------------------|---------------|--------|
| `model/addModel` | `/api/v1/models` | POST (multipart) |
| `model/page` | `/api/v1/models` | GET |
| `model/find` | `/api/v1/models/{id}` | GET |
| `model/count` | `/api/v1/models/count` | GET |
| `model/remove` | `/api/v1/models/{id}` | DELETE |
| `video/save` | `/api/v1/videos` | POST |
| `video/page` | `/api/v1/videos` | GET |
| `video/find` | `/api/v1/videos/{id}` | GET |
| `video/make` | `/api/v1/videos/{id}/synthesize` | POST |
| `video/modify` | `/api/v1/videos/{id}` | PATCH |
| `video/count` | `/api/v1/videos/count` | GET |
| `video/export` | `/api/v1/videos/{id}/download` | GET |
| `video/remove` | `/api/v1/videos/{id}` | DELETE |
| `voice/audition` | `/api/v1/voices/audition` | POST |
| `context/get` | `localStorage` | — |
| `context/save` | `localStorage` | — |
| `file.selectFile` | Web File API | — |
| `app.minimize/maximize/close` | Removed (web) | — |

### Database Migration

| SQLite Table | PostgreSQL Table | Changes |
|-------------|-----------------|---------|
| `f2f_model` | `avatar_models` | Added `owner_id` for multi-tenancy |
| `video` | `videos` | Added `owner_id`, `celery_task_id`, `updated_at` |
| `voice` | `voices` | Added `owner_id` |
| `context` | Removed | Replaced by `localStorage` + user preferences |
| — | `users` | New table for authentication |

### Key Architecture Changes

| Aspect | Electron (Before) | SaaS (After) |
|--------|-------------------|--------------|
| **Auth** | None (single user) | JWT + OAuth2 |
| **Database** | SQLite (local file) | PostgreSQL (multi-tenant) |
| **File Storage** | Local filesystem | Abstracted (local/S3) |
| **Job Queue** | Polling loop (`loopPending`) | Celery + Redis |
| **Progress Updates** | IPC polling | WebSocket push |
| **File Dialogs** | Electron native | Web File API |
| **Window Controls** | Electron frame | Removed (browser) |
| **Video Export** | `fs.copyFileSync` | HTTP download |
| **FFmpeg** | Bundled binary | Server-side `ffmpeg-python` |

## File Structure

```
Duix-Avatar/
├── backend/                    # Python FastAPI backend
│   ├── app/
│   │   ├── api/v1/            # REST endpoints
│   │   ├── clients/           # GPU service HTTP clients
│   │   ├── core/              # Config, security, storage
│   │   ├── db/                # SQLAlchemy + Alembic
│   │   ├── models/            # ORM models
│   │   ├── schemas/           # Pydantic schemas
│   │   └── tasks/             # Celery async tasks
│   ├── docker-compose.yml     # Full stack deployment
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/                   # Vue 3 SPA
│   ├── src/
│   │   ├── api/               # HTTP client (replaces IPC)
│   │   ├── assets/            # Images, CSS
│   │   ├── client/            # Web file picker (replaces Electron)
│   │   ├── components/        # Vue components
│   │   ├── i18n/              # Internationalization
│   │   ├── router/            # Vue Router (web history)
│   │   ├── stores/            # Pinia stores
│   │   ├── utils/             # Utilities
│   │   └── views/             # Page views
│   ├── Dockerfile
│   ├── nginx.conf
│   └── package.json
├── src/                        # Original Electron source (preserved)
├── plans/                      # Architecture analysis
│   └── saas-migration-analysis.md
└── MIGRATION_GUIDE.md          # This file
```

## Environment Variables

See `backend/.env.example` for all configuration options.

Key variables to set in production:
- `SECRET_KEY` — Random secret for app security
- `JWT_SECRET_KEY` — Random secret for JWT tokens
- `DATABASE_URL` — PostgreSQL connection string
- `CORS_ORIGINS` — Allowed frontend origins
- `STORAGE_TYPE` — `local` or `s3`
