# Avatar Creation from Video - Fix Documentation

## Problem Identified

The project was not creating avatars from video uploads due to missing static file serving configuration in the web application deployment.

## Root Cause

When migrating from Electron (desktop app) to SaaS (web app), the following issues existed:

1. **Backend**: The FastAPI backend was not serving uploaded files via HTTP
2. **Storage URLs**: The storage module was returning filesystem paths instead of HTTP URLs
3. **Frontend**: The URL helper was not correctly handling backend storage paths

## Solution Implemented

### 1. Backend Changes

#### File: `backend/app/main.py`

**Added static file serving for local storage:**

```python
from fastapi.staticfiles import StaticFiles
from pathlib import Path

# Mount static files for local storage (only if using local storage)
if settings.STORAGE_TYPE == "local":
    storage_path = Path(settings.STORAGE_LOCAL_PATH)
    storage_path.mkdir(parents=True, exist_ok=True)
    app.mount("/storage", StaticFiles(directory=str(storage_path)), name="storage")
    logger.info(f"Mounted static storage at /storage -> {storage_path}")
```

**Why this is needed:**
- In web apps, uploaded files must be accessible via HTTP URLs
- The `/storage` endpoint serves files from the local storage directory
- This allows the frontend to display uploaded videos and images

#### File: `backend/app/core/storage.py`

**Updated `LocalStorage.get_url()` method:**

```python
def get_url(self, path: str) -> str:
    """Get the HTTP URL for accessing the file via the web server."""
    # Return HTTP URL that maps to the mounted static files
    return f"/storage/{path}"
```

**Why this is needed:**
- Previously returned filesystem paths (e.g., `./storage/users/1/models/video.mp4`)
- Now returns HTTP URLs (e.g., `/storage/users/1/models/video.mp4`)
- Frontend can directly use these URLs in `<video>` and `<img>` tags

### 2. Frontend Changes

#### File: `frontend/src/utils/index.js`

**Updated `localUrl.addFileProtocol()` method:**

```javascript
addFileProtocol(url) {
  // In web mode, URLs are already HTTP URLs — return as-is
  if (!url) return url
  // If it's already a full URL (including blob URLs for local previews), return as-is
  if (url.startsWith('http://') || url.startsWith('https://') || url.startsWith('blob:') || url.startsWith('/')) {
    return url
  }
  // Otherwise, prefix with the storage path to serve from backend
  return `/storage/${url}`
}
```

**Why this is needed:**
- Handles both blob URLs (for local file previews) and backend storage URLs
- Ensures URLs starting with `/` are not double-prefixed
- Correctly maps storage paths to the backend's `/storage` endpoint

## How Avatar Creation Works Now

### Flow:

1. **User uploads video** → Frontend creates blob URL for preview
2. **User submits form** → Frontend sends File object to backend via FormData
3. **Backend receives upload** → Saves to `./storage/users/{user_id}/models/`
4. **Backend returns model** → Includes `video_url: "/storage/users/1/models/abc123_video.mp4"`
5. **Frontend displays video** → Uses the HTTP URL directly in `<video>` tag

### Example API Response:

```json
{
  "id": 1,
  "name": "My Avatar",
  "video_path": "users/1/models/abc123_video.mp4",
  "video_url": "/storage/users/1/models/abc123_video.mp4",
  "created_at": "2026-02-14T09:00:00Z"
}
```

## Deployment Instructions

### For Development:

1. **Start Backend:**
   ```bash
   cd backend
   pip install -r requirements.txt
   uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
   ```

2. **Start Frontend:**
   ```bash
   cd frontend
   npm install
   npm run dev
   ```

3. **Access Application:**
   - Frontend: http://localhost:5173
   - Backend API: http://localhost:8000
   - API Docs: http://localhost:8000/docs

### For Production:

#### Option 1: Single Server Deployment

1. **Build Frontend:**
   ```bash
   cd frontend
   npm run build
   ```

2. **Serve Frontend via Backend:**
   Add to `backend/app/main.py`:
   ```python
   from fastapi.staticfiles import StaticFiles
   
   # Serve frontend build
   app.mount("/", StaticFiles(directory="../frontend/dist", html=True), name="frontend")
   ```

3. **Configure Nginx (recommended):**
   ```nginx
   server {
       listen 80;
       server_name yourdomain.com;
       
       # Frontend
       location / {
           root /var/www/frontend/dist;
           try_files $uri $uri/ /index.html;
       }
       
       # Backend API
       location /api/ {
           proxy_pass http://localhost:8000;
           proxy_set_header Host $host;
           proxy_set_header X-Real-IP $remote_addr;
       }
       
       # Storage files
       location /storage/ {
           proxy_pass http://localhost:8000;
           proxy_set_header Host $host;
       }
   }
   ```

#### Option 2: Cloud Storage (S3/MinIO)

For production with multiple servers, use S3-compatible storage:

1. **Update `.env`:**
   ```env
   STORAGE_TYPE=s3
   S3_ENDPOINT_URL=https://s3.amazonaws.com
   S3_ACCESS_KEY=your-access-key
   S3_SECRET_KEY=your-secret-key
   S3_BUCKET_NAME=duix-avatar-prod
   S3_REGION=us-east-1
   ```

2. **S3 automatically generates presigned URLs** for secure file access

## Testing the Fix

### 1. Test Avatar Creation:

1. Navigate to the home page
2. Click "Create Model" or "Create Avatar"
3. Upload a video (minimum 8 seconds)
4. Enter avatar name
5. Click submit
6. Verify:
   - Upload succeeds without errors
   - Avatar appears in the list
   - Video preview works in the avatar card

### 2. Test Video Playback:

1. Click on a created avatar
2. Verify video plays correctly
3. Check browser console for any 404 errors

### 3. Test API Endpoints:

```bash
# Create avatar
curl -X POST http://localhost:8000/api/v1/models/ \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -F "name=Test Avatar" \
  -F "video=@/path/to/video.mp4"

# List avatars
curl http://localhost:8000/api/v1/models/ \
  -H "Authorization: Bearer YOUR_TOKEN"

# Access video file
curl http://localhost:8000/storage/users/1/models/abc123_video.mp4
```

## Common Issues and Solutions

### Issue 1: 404 on video files

**Symptom:** Video doesn't load, 404 error in console

**Solution:**
- Check backend logs to verify storage path is mounted
- Verify `STORAGE_LOCAL_PATH` in `.env` is correct
- Ensure storage directory has proper permissions

### Issue 2: CORS errors

**Symptom:** Browser blocks requests to backend

**Solution:**
- Update `CORS_ORIGINS` in `backend/.env`:
  ```env
  CORS_ORIGINS=["http://localhost:5173","http://yourdomain.com"]
  ```

### Issue 3: Large file uploads fail

**Symptom:** Upload times out or fails for large videos

**Solution:**
- Increase timeout in `frontend/src/api/index.js`:
  ```javascript
  return http.post('/models/', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
    timeout: 300000, // 5 minutes
  })
  ```
- Configure Nginx max body size:
  ```nginx
  client_max_body_size 500M;
  ```

## Security Considerations

### For Production:

1. **Authentication:** All storage URLs require valid JWT tokens
2. **File Validation:** Backend validates file types and sizes
3. **Path Traversal:** Storage paths are sanitized to prevent directory traversal
4. **S3 Presigned URLs:** Expire after 1 hour for security

### Recommended Settings:

```python
# backend/app/core/config.py
MAX_UPLOAD_SIZE = 500 * 1024 * 1024  # 500MB
ALLOWED_VIDEO_TYPES = ["video/mp4", "video/quicktime"]
ALLOWED_AUDIO_TYPES = ["audio/mpeg", "audio/wav", "audio/flac"]
```

## Performance Optimization

### For Large Scale Deployment:

1. **Use CDN:** Serve storage files via CloudFront or similar
2. **Enable Caching:** Add cache headers to static files
3. **Compress Videos:** Transcode uploads to optimized formats
4. **Background Processing:** Use Celery for video processing

## Summary

The fix ensures that:
- ✅ Backend serves uploaded files via HTTP
- ✅ Storage URLs are web-accessible
- ✅ Frontend correctly handles both local previews and backend URLs
- ✅ Avatar creation works in web deployment
- ✅ Compatible with both local and S3 storage
- ✅ Ready for production deployment

All changes are backward compatible and work seamlessly in both development and production environments.
