#!/bin/bash

# Start Development Environment Script
# This script starts all services for local testing

set -e

echo "🚀 Starting Vision Avatar Development Environment..."
echo ""

# Check if Docker is running
if ! docker info > /dev/null 2>&1; then
    echo "❌ Error: Docker is not running. Please start Docker and try again."
    exit 1
fi

# Check if docker-compose is available
if ! command -v docker-compose &> /dev/null; then
    echo "❌ Error: docker-compose is not installed. Please install it and try again."
    exit 1
fi

# Stop any existing containers
echo "🛑 Stopping existing containers..."
docker-compose -f docker-compose.dev.yml down

# Build and start services
echo "🔨 Building and starting services..."
docker-compose -f docker-compose.dev.yml up --build -d

# Wait for services to be healthy
echo "⏳ Waiting for services to be ready..."
sleep 10

# Check service health
echo ""
echo "🔍 Checking service health..."

# Check PostgreSQL
if docker-compose -f docker-compose.dev.yml exec -T postgres pg_isready -U visionavatar > /dev/null 2>&1; then
    echo "✅ PostgreSQL is ready"
else
    echo "⚠️  PostgreSQL is not ready yet"
fi

# Check Redis
if docker-compose -f docker-compose.dev.yml exec -T redis redis-cli ping > /dev/null 2>&1; then
    echo "✅ Redis is ready"
else
    echo "⚠️  Redis is not ready yet"
fi

# Check Backend
if curl -s http://localhost:8000/health > /dev/null 2>&1; then
    echo "✅ Backend API is ready"
else
    echo "⚠️  Backend API is not ready yet (may take a few more seconds)"
fi

# Check Frontend
if curl -s http://localhost:5173 > /dev/null 2>&1; then
    echo "✅ Frontend is ready"
else
    echo "⚠️  Frontend is not ready yet (may take a few more seconds)"
fi

# Check Nginx
if curl -s http://localhost:8080 > /dev/null 2>&1; then
    echo "✅ Nginx proxy is ready"
else
    echo "⚠️  Nginx proxy is not ready yet"
fi

echo ""
echo "✨ Development environment is starting up!"
echo ""
echo "📍 Access points:"
echo "   - Web App (via Nginx):    http://localhost:8080"
echo "   - Frontend (direct):      http://localhost:5173"
echo "   - Backend API:            http://localhost:8000"
echo "   - API Documentation:      http://localhost:8000/docs"
echo "   - PostgreSQL:             localhost:5432"
echo "   - Redis:                  localhost:6379"
echo ""
echo "📝 Useful commands:"
echo "   - View logs:              docker-compose -f docker-compose.dev.yml logs -f"
echo "   - View backend logs:      docker-compose -f docker-compose.dev.yml logs -f backend"
echo "   - View frontend logs:     docker-compose -f docker-compose.dev.yml logs -f frontend"
echo "   - Stop services:          docker-compose -f docker-compose.dev.yml down"
echo "   - Restart a service:      docker-compose -f docker-compose.dev.yml restart <service>"
echo ""
echo "🎯 Next steps:"
echo "   1. Wait 30 seconds for all services to fully initialize"
echo "   2. Open http://localhost:8080 in your browser"
echo "   3. Create a test account and try uploading a video"
echo ""
echo "💡 Tip: Run './view-logs.sh' to monitor all service logs"
