#!/bin/bash

# Stop Development Environment Script

echo "🛑 Stopping Vision Avatar Development Environment..."
docker-compose -f docker-compose.dev.yml down

echo ""
echo "✅ All services stopped"
echo ""
echo "💡 To remove all data (database, storage, etc.), run:"
echo "   docker-compose -f docker-compose.dev.yml down -v"
