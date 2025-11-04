#!/bin/bash

set -e  # Exit on any error

echo "🐳 Starting Redis for testing..."
# Stop and remove existing container if it exists
docker stop redis-test 2>/dev/null || true
docker rm redis-test 2>/dev/null || true

# Start fresh Redis container
docker run -d --name redis-test -p 6379:6379 redis:latest

echo "⏳ Waiting for Redis to be ready..."
sleep 5

# Wait for Redis to be actually ready
echo "🔍 Checking Redis connection..."
timeout=30
while [ $timeout -gt 0 ]; do
    if docker exec redis-test redis-cli ping 2>/dev/null | grep -q PONG; then
        echo "✓ Redis is ready!"
        break
    fi
    echo "  Waiting for Redis... ($timeout seconds left)"
    sleep 1
    timeout=$((timeout - 1))
done

if [ $timeout -eq 0 ]; then
    echo "❌ Redis failed to start within 30 seconds"
    docker logs redis-test
    exit 1
fi

echo "🧪 Running coalescing tests..."
python3 test_coalescing.py

echo "🧹 Cleaning up Redis..."
docker stop redis-test
docker rm redis-test

echo "✅ Test completed!"
