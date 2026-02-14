# Vision Avatar - AI Avatar Synthesis Platform

[![Production Ready](https://img.shields.io/badge/status-production%20ready-brightgreen)]()
[![License](https://img.shields.io/badge/license-MIT-blue)]()
[![Docker](https://img.shields.io/badge/docker-ready-blue)]()

> Transform videos into AI-powered avatars with voice cloning and video synthesis capabilities.

## 🌟 Features

- **Avatar Creation**: Upload videos to create personalized AI avatars
- **Voice Cloning**: Train custom voice models from video audio
- **Video Synthesis**: Generate new videos with your avatar speaking any text
- **Real-time Processing**: Background workers with progress tracking
- **Multi-user Support**: JWT authentication and user-scoped data
- **Production Ready**: Docker deployment with monitoring and logging

## 🏗️ Architecture

### Technology Stack

**Backend**:
- FastAPI (Python 3.11+)
- PostgreSQL (Database)
- Redis (Cache & Queue)
- Celery (Background Workers)
- SQLAlchemy (ORM)

**Frontend**:
- Vue 3
- Vite
- TDesign UI
- Axios

**Infrastructure**:
- Docker & Docker Compose
- Nginx (Reverse Proxy)
- S3-compatible Storage
- Celery Flower (Monitoring)

**GPU Services**:
- Face2Face (F2F) - Video synthesis
- Text-to-Speech (TTS) - Voice cloning

## 🚀 Quick Start

### Prerequisites

- Docker & Docker Compose
- 8GB+ RAM
- GPU services (F2F, TTS) running

### Development Setup

1. **Clone the repository**:
   ```bash
   git clone https://github.com/yourusername/vision-avatar.git
   cd vision-avatar
   ```

2. **Configure environment**:
   ```bash
   cp backend/.env.example backend/.env
   # Edit backend/.env with your settings
   ```

3. **Start services**:
   ```bash
   chmod +x start-dev.sh
   ./start-dev.sh
   ```

4. **Access the application**:
   - Web App: http://localhost:8080
   - API Docs: http://localhost:8000/docs
   - Celery Flower: http://localhost:5555

### Production Deployment

See [`PRODUCTION_READINESS_REPORT.md`](PRODUCTION_READINESS_REPORT.md) for complete deployment guide.

```bash
# Configure production environment
cp backend/.env.prod.example backend/.env.prod
# Edit with production secrets

# Deploy
docker-compose -f docker-compose.prod.yml up -d
```

## 📖 Documentation

| Document | Description |
|----------|-------------|
| [Production Readiness Report](PRODUCTION_READINESS_REPORT.md) | Complete deployment guide |
| [Production Verification](PRODUCTION_VERIFICATION_REPORT.md) | Verification results |
| [Architectural Diagnosis](ARCHITECTURAL_DIAGNOSIS.md) | Technical deep-dive |
| [Web Viewer Setup](WEB_VIEWER_SETUP.md) | Testing environment |
| [Rebranding Guide](REBRANDING_COMPLETE.md) | Project rebranding details |

## 🎯 Usage

### 1. Create an Avatar

```bash
# Register account
curl -X POST http://localhost:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email":"user@example.com","username":"user","password":"pass123"}'

# Login
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"user@example.com","password":"pass123"}'

# Upload video to create avatar
curl -X POST http://localhost:8000/api/v1/models/ \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -F "name=My Avatar" \
  -F "video=@video.mp4"
```

### 2. Synthesize Video

```bash
# Create video job
curl -X POST http://localhost:8000/api/v1/videos/ \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"name":"Test Video","model_id":1,"text_content":"Hello world"}'

# Trigger synthesis
curl -X POST http://localhost:8000/api/v1/videos/1/synthesize \
  -H "Authorization: Bearer YOUR_TOKEN"

# Check status
curl http://localhost:8000/api/v1/videos/1 \
  -H "Authorization: Bearer YOUR_TOKEN"
```

## 🔧 Configuration

### Environment Variables

Key configuration in `backend/.env`:

```env
# Application
APP_NAME=Vision Avatar
DEBUG=false

# Database
DATABASE_URL=postgresql+asyncpg://visionavatar:password@localhost:5432/visionavatar_db

# GPU Services
F2F_SERVICE_URL=http://f2f-service:8383/easy
TTS_SERVICE_URL=http://tts-service:18180

# Storage
STORAGE_TYPE=s3  # or 'local'
S3_BUCKET_NAME=vision-avatar-prod

# Security
JWT_SECRET_KEY=your-secret-key
CORS_ORIGINS=["https://yourdomain.com"]
```

## 🛡️ Security

- **Authentication**: JWT tokens with expiration
- **Authorization**: User-scoped data access
- **Rate Limiting**: 10 req/s API, 2 req/s uploads
- **Security Headers**: XSS, CSRF, clickjacking protection
- **Input Validation**: Pydantic schemas
- **HTTPS Ready**: SSL configuration included

## 📊 Monitoring

### Health Checks

```bash
# Backend health
curl http://localhost:8000/health

# Celery worker status
docker exec vision-celery-worker celery -A app.tasks.celery_app inspect active

# Database connection
docker exec vision-postgres pg_isready -U visionavatar
```

### Celery Flower

Monitor background tasks at http://localhost:5555

### Logs

```bash
# All services
docker-compose logs -f

# Specific service
docker-compose logs -f backend
docker-compose logs -f celery-worker
```

## 🧪 Testing

```bash
# Run automated tests
./test-avatar-creation.sh

# Manual testing
# 1. Open http://localhost:8080
# 2. Register account
# 3. Upload video
# 4. Create synthesis job
# 5. Monitor progress
# 6. Download result
```

## 🤝 Contributing

Contributions are welcome! Please follow these steps:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📝 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- FastAPI for the excellent web framework
- Vue.js for the reactive frontend
- Celery for background task processing
- Docker for containerization

## 📧 Contact

- **Project**: Vision Avatar
- **Repository**: https://github.com/yourusername/vision-avatar
- **Issues**: https://github.com/yourusername/vision-avatar/issues

## 🗺️ Roadmap

- [ ] WebSocket support for real-time progress
- [ ] Batch video processing
- [ ] Multi-language support
- [ ] Video preview generation
- [ ] Cost tracking and billing
- [ ] Advanced voice customization
- [ ] Mobile app support

## 📈 Status

- **Version**: 1.0.0
- **Status**: Production Ready ✅
- **Last Updated**: 2026-02-14
- **Deployment**: Approved for production

---

**Built with ❤️ by the Vision Avatar Team**
