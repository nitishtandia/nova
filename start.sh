#!/usr/bin/env bash

echo "========================================================"
echo "          NOVA — Personal AI Operating System           "
echo "========================================================"

# Ensure data directory exists
mkdir -p data

# Check python virtual environment or dependencies
if ! python3 -c "import fastapi, uvicorn, aiosqlite, psutil, httpx, pypdf" 2>/dev/null; then
    echo "Installing backend dependencies..."
    pip3 install -r requirements.txt
fi

if [ ! -d frontend/node_modules ]; then
    echo "Installing frontend dependencies..."
    (cd frontend && npm ci)
fi

echo "Starting Nova Backend on http://localhost:8000..."
python3 -m uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload &
BACKEND_PID=$!

echo "Starting Nova Frontend HUD on http://localhost:3000..."
cd frontend && npm run dev &
FRONTEND_PID=$!

trap "kill $BACKEND_PID $FRONTEND_PID; exit" INT TERM EXIT

wait
