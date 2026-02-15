#!/bin/bash

# View logs for all services or a specific service

if [ -z "$1" ]; then
    echo "📋 Viewing logs for all services (Ctrl+C to exit)..."
    echo ""
    docker-compose -f docker-compose.dev.yml logs -f
else
    echo "📋 Viewing logs for $1 (Ctrl+C to exit)..."
    echo ""
    docker-compose -f docker-compose.dev.yml logs -f "$1"
fi
