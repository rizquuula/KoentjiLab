#!/bin/bash
# KoentjiLab Startup Script

set -e

echo "🚀 Starting KoentjiLab..."

# Check if .env exists
if [ ! -f .env ]; then
    echo "❌ Error: .env file not found"
    echo "   Run: cp .env.example .env"
    echo "   Then configure your settings"
    exit 1
fi

# Check if dependencies are installed
if [ ! -d .venv ]; then
    echo "📦 Installing dependencies..."
    uv sync
fi

# Start the application
echo "✅ Starting server on http://0.0.0.0:8000"
echo ""

# Set PYTHONPATH to include src directory
export PYTHONPATH="${PYTHONPATH:+$PYTHONPATH:}src"

# Check if we're in development or production mode
if grep -q "DEBUG=True" .env 2>/dev/null; then
    echo "🔧 Running in DEVELOPMENT mode (with auto-reload)"
    uv run uvicorn src.main:app --reload --host 0.0.0.0 --port 8000
else
    echo "🔒 Running in PRODUCTION mode"
    uv run uvicorn src.main:app --host 0.0.0.0 --port 8000 --workers 4
fi
