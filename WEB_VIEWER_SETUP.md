# Web Viewer Setup Guide

This guide will help you set up a complete web viewer environment to test the Duix Avatar application before deployment.

## 🎯 Overview

The web viewer provides a production-like environment with:
- ✅ Full backend API with database
- ✅ Frontend development server with hot reload
- ✅ Nginx reverse proxy (production-like routing)
- ✅ Redis for background tasks
- ✅ Celery workers for video processing
- ✅ All services containerized with Docker

## 📋 Prerequisites

Before starting, ensure you have:

1. **Docker Desktop** installed and running
   - Download: https://www.docker.com/products/docker-desktop
   - Minimum version: 20.10+

2. **Docker Compose** installed
   - Usually included with Docker Desktop
   - Check: `docker-compose --version`

3. **At least 4GB RAM** available for Docker

4. **Ports available:**
   - 8080 (Nginx - main access point)
   - 5173 (Frontend direct access)
   - 8000 (Backend API)
   - 5432 (PostgreSQL)
   - 6379 (Redis)

## 🚀 Quick Start

### Option 1: Using the Start Script (Recommended)

```bash
# Make scripts executable
chmod +x start-dev.sh stop-dev.sh view-logs.sh

# Start all services
./start-dev.sh

# Wait 30 seconds for services to initialize
# Then open http://localhost:8080 in your browser
```

### Option 2: Manual Docker Compose

```bash
# Start all services
docker-compose -f docker-compose.dev.yml up --build -d

# View logs
docker-compose -f docker-compose.dev.yml logs -f

# Stop services
docker-compose -f docker-compose.dev.yml down
```

## 🌐 Access Points

Once started, you can access:

| Service | URL | Description |
|---------|-----|-------------|
| **Web App (Nginx)** | http://localhost:8080 | Main access point (production-like) |
| **Frontend Direct** | http://localhost:5173 | Direct Vite dev server (with HMR) |
| **Backend API** | http://localhost:8000 | REST API endpoints |
| **API Docs** | http://localhost:8000/docs | Interactive API documentation |
| **PostgreSQL** | localhost:5432 | Database (user: duix, pass: duix_password) |
| **Redis** | localhost:6379 | Cache and task queue |

## 📝 Testing the Avatar Creation

### 1. Create a Test Account

```bash
# Using curl
curl -X POST http://localhost:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "email": "test@example.com",
    "username": "testuser",
    "password": "testpass123"
  }'

# Or use the web interface at http://localhost:8080
```

### 2. Login

```bash
# Using curl
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "email": "test@example.com",
    "password": "testpass123"
  }'

# Save the returned token for subsequent requests
```

### 3. Upload a Video to Create Avatar

Via Web Interface:
1. Open http://localhost:8080
2. Login with your test account
3. Click "Create Model" or "Create Avatar"
4. Upload a video (minimum 8 seconds, MP4 format)
5. Enter avatar name
6. Click submit
7. Verify the avatar appears in your list

Via API:
```bash
# Replace YOUR_TOKEN with the token from login
curl -X POST http://localhost:8000/api/v1/models/ \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -F "name=Test Avatar" \
  -F "video=@/path/to/your/video.mp4"
```

### 4. Verify Avatar Creation

```bash
# List all avatars
curl http://localhost:8000/api/v1/models/ \
  -H "Authorization: Bearer YOUR_TOKEN"

# Check if video is accessible
curl -I http://localhost:8080/storage/users/1/models/[video-filename].mp4
```

## 🔍 Monitoring and Debugging

### View All Logs

```bash
./view-logs.sh
```

### View Specific Service Logs

```bash
# Backend logs
./view-logs.sh backend

# Frontend logs
./view-logs.sh frontend

# Database logs
./view-logs.sh postgres

# Celery worker logs
./view-logs.sh celery-worker

# Nginx logs
./view-logs.sh nginx
```

### Check Service Status

```bash
# List all running containers
docker-compose -f docker-compose.dev.yml ps

# Check specific service health
docker-compose -f docker-compose.dev.yml exec backend curl http://localhost:8000/health
```

### Access Database

```bash
# Connect to PostgreSQL
docker-compose -f docker-compose.dev.yml exec postgres psql -U duix -d duix_avatar

# Run SQL queries
# Example: SELECT * FROM avatar_models;
```

### Access Redis

```bash
# Connect to Redis CLI
docker-compose -f docker-compose.dev.yml exec redis redis-cli

# Check keys
# Example: KEYS *
```

## 🛠️ Common Commands

### Restart a Service

```bash
# Restart backend
docker-compose -f docker-compose.dev.yml restart backend

# Restart frontend
docker-compose -f docker-compose.dev.yml restart frontend
```

### Rebuild a Service

```bash
# Rebuild and restart backend
docker-compose -f docker-compose.dev.yml up -d --build backend

# Rebuild all services
docker-compose -f docker-compose.dev.yml up -d --build
```

### Clean Up

```bash
# Stop all services
./stop-dev.sh

# Stop and remove all data (database, storage, etc.)
docker-compose -f docker-compose.dev.yml down -v

# Remove all Docker images
docker-compose -f docker-compose.dev.yml down --rmi all -v
```

## 🐛 Troubleshooting

### Issue: Port Already in Use

**Error:** `Bind for 0.0.0.0:8080 failed: port is already allocated`

**Solution:**
```bash
# Find what's using the port
lsof -i :8080  # macOS/Linux
netstat -ano | findstr :8080  # Windows

# Kill the process or change the port in docker-compose.dev.yml
```

### Issue: Services Not Starting

**Solution:**
```bash
# Check Docker is running
docker info

# Check logs for errors
docker-compose -f docker-compose.dev.yml logs

# Restart Docker Desktop and try again
```

### Issue: Database Connection Failed

**Solution:**
```bash
# Wait for PostgreSQL to be ready
docker-compose -f docker-compose.dev.yml exec postgres pg_isready -U duix

# If not ready, restart the service
docker-compose -f docker-compose.dev.yml restart postgres

# Check database logs
docker-compose -f docker-compose.dev.yml logs postgres
```

### Issue: Frontend Not Loading

**Solution:**
```bash
# Check if node_modules are installed
docker-compose -f docker-compose.dev.yml exec frontend ls -la node_modules

# Rebuild frontend
docker-compose -f docker-compose.dev.yml up -d --build frontend

# Check frontend logs
docker-compose -f docker-compose.dev.yml logs frontend
```

### Issue: Video Upload Fails

**Symptoms:** Upload times out or returns 413 error

**Solution:**
1. Check Nginx max body size in `nginx.conf` (should be 500M)
2. Check backend timeout settings
3. Verify storage directory permissions:
   ```bash
   docker-compose -f docker-compose.dev.yml exec backend ls -la /app/storage
   ```

### Issue: Video Not Playing

**Symptoms:** 404 error when accessing video URL

**Solution:**
1. Check if file exists in storage:
   ```bash
   docker-compose -f docker-compose.dev.yml exec backend ls -la /app/storage/users/
   ```
2. Verify storage is mounted correctly:
   ```bash
   docker-compose -f docker-compose.dev.yml exec backend env | grep STORAGE
   ```
3. Check backend logs for storage errors:
   ```bash
   docker-compose -f docker-compose.dev.yml logs backend | grep storage
   ```

## 🔐 Security Notes

### For Development Only

This setup is for **development and testing only**. Do not use in production:

- Default passwords are used
- Debug mode is enabled
- CORS is wide open
- No HTTPS/SSL
- No rate limiting
- No authentication on some services

### For Production Deployment

See the main deployment documentation for production-ready configuration including:
- Strong passwords and secrets
- HTTPS/SSL certificates
- Proper CORS configuration
- Rate limiting
- Authentication on all services
- Monitoring and logging
- Backup strategies

## 📊 Performance Testing

### Load Testing with Apache Bench

```bash
# Test API endpoint
ab -n 100 -c 10 http://localhost:8000/health

# Test with authentication
ab -n 100 -c 10 -H "Authorization: Bearer YOUR_TOKEN" \
  http://localhost:8000/api/v1/models/
```

### Monitor Resource Usage

```bash
# Check container resource usage
docker stats

# Check specific container
docker stats duix-backend
```

## 🎨 Customization

### Change Ports

Edit `docker-compose.dev.yml`:

```yaml
services:
  nginx:
    ports:
      - "9090:80"  # Change 8080 to 9090
```

### Add Environment Variables

Edit `docker-compose.dev.yml` under the service's `environment` section:

```yaml
services:
  backend:
    environment:
      - DEBUG=true
      - YOUR_CUSTOM_VAR=value
```

### Mount Additional Volumes

```yaml
services:
  backend:
    volumes:
      - ./backend:/app
      - ./custom-config:/app/config  # Add custom volume
```

## 📚 Additional Resources

- [Docker Documentation](https://docs.docker.com/)
- [Docker Compose Documentation](https://docs.docker.com/compose/)
- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [Vue.js Documentation](https://vuejs.org/)
- [Nginx Documentation](https://nginx.org/en/docs/)

## 🆘 Getting Help

If you encounter issues:

1. Check the logs: `./view-logs.sh`
2. Review this troubleshooting guide
3. Check the main documentation: `AVATAR_CREATION_FIX.md`
4. Verify all prerequisites are met
5. Try a clean restart:
   ```bash
   docker-compose -f docker-compose.dev.yml down -v
   ./start-dev.sh
   ```

## ✅ Verification Checklist

Before considering the setup complete, verify:

- [ ] All services are running: `docker-compose -f docker-compose.dev.yml ps`
- [ ] Web app loads: http://localhost:8080
- [ ] Can create an account
- [ ] Can login successfully
- [ ] Can upload a video
- [ ] Avatar appears in the list
- [ ] Video preview works
- [ ] No errors in browser console
- [ ] No errors in service logs

## 🎉 Success!

Once all checks pass, your web viewer is ready for testing. You can now:

1. Test all features before deployment
2. Demonstrate the app to stakeholders
3. Perform user acceptance testing
4. Identify and fix issues in a safe environment
5. Prepare for production deployment with confidence

Happy testing! 🚀
