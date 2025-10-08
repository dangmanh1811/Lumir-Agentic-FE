#!/bin/bash
# Quick start script for Lumir Frontend

set -e

echo "======================================"
echo "🚀 Lumir Frontend Quick Start"
echo "======================================"
echo ""

# Check if .env exists, if not create from .env.example
if [ ! -f ".env" ]; then
    echo "⚠️  .env file not found"
    
    if [ -f ".env.example" ]; then
        echo "📝 Creating .env from .env.example..."
        cp .env.example .env
        echo "✅ .env file created"
    else
        echo "📝 Creating default .env..."
        cat > .env << EOL
# Frontend Configuration
API_BASE_URL=http://localhost:8009
FRONTEND_PORT=3000
EOL
        echo "✅ Default .env file created"
    fi
    echo ""
fi

# Load environment variables
if [ -f ".env" ]; then
    export $(cat .env | grep -v '^#' | xargs)
fi

# Check if backend is running
echo "🔍 Checking backend API..."
BACKEND_URL="${API_BASE_URL:-http://localhost:8009}"
if curl -s "${BACKEND_URL}/api/v1/health" > /dev/null 2>&1; then
    echo "✅ Backend API is running at ${BACKEND_URL}"
else
    echo "⚠️  Backend API is not running at ${BACKEND_URL}"
    echo "   Please start the backend first:"
    echo "   cd .. && python -m uvicorn src.lumir_agentic.api.v1:app --host 0.0.0.0 --port 8009"
    echo ""
    read -p "Do you want to continue anyway? (y/N) " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        exit 1
    fi
fi

echo ""
echo "======================================"
echo "Starting Frontend Server..."
echo "======================================"
echo ""

# Check which server to use
if command -v python3 &> /dev/null; then
    echo "🐍 Starting Python server..."
    python3 serve.py
elif command -v python &> /dev/null; then
    echo "🐍 Starting Python server..."
    python serve.py
elif command -v node &> /dev/null; then
    echo "🟢 Starting Node.js server..."
    node server.js
else
    echo "❌ Error: Neither Python nor Node.js found"
    echo "   Please install Python 3 or Node.js to run the server"
    exit 1
fi

