# 🎨 Rebranding Guide: Duix → Vision-avatar

## Overview
This document tracks the rebranding of the project from "Duix" to "Vision-avatar".

## Changes Required

### Database References
- Username: `duix` → `visionavatar`
- Password: `duix_password` → `visionavatar_password`
- Database: `duix_avatar` → `visionavatar_db`
- S3 Bucket: `duix-avatar` → `vision-avatar-storage`

### Container Names
- `duix-postgres` → `vision-postgres`
- `duix-redis` → `vision-redis`
- `duix-backend` → `vision-backend`
- `duix-celery-worker` → `vision-celery-worker`
- `duix-frontend` → `vision-frontend`
- `duix-nginx` → `vision-nginx`

### Application Names
- Celery app: `duix_avatar` → `vision_avatar`
- All references to "Duix" in code/docs → "Vision Avatar" or "Vision-avatar"

## Files to Update

### Backend Configuration
- ✅ `backend/.env`
- ✅ `backend/.env.example`
- ✅ `backend/.env.prod.example`
- ✅ `backend/app/core/config.py`

### Docker Configuration
- ✅ `docker-compose.dev.yml`
- ✅ `docker-compose.prod.yml`

### Backend Code
- ✅ `backend/app/tasks/celery_app.py`
- ✅ `backend/app/main.py`

### Documentation
- ✅ All `.md` files

### Git
- ✅ Initialize new repository
- ✅ Create `.gitignore`
- ✅ Initial commit

## Execution Status
- [x] Identify all "Duix" references
- [ ] Update backend configuration files
- [ ] Update Docker configuration
- [ ] Update backend code
- [ ] Update documentation
- [ ] Initialize new git repository
- [ ] Verify all changes
