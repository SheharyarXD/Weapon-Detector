#!/bin/bash
echo "=== SentinelAI Weapon Detection System ==="
echo "Starting FastAPI backend + React frontend..."

# Start FastAPI backend in background
echo "Starting FastAPI backend on port 8000..."
python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload &
BACKEND_PID=$!

# Wait for backend to be ready
sleep 3

# Start frontend dev server
echo "Starting React frontend on port 3000..."
npm run dev &
FRONTEND_PID=$!

echo ""
echo "=== System Ready ==="
echo "Frontend: http://localhost:3000"
echo "Backend API: http://localhost:8000"
echo ""
echo "Press Ctrl+C to stop all services"

# Trap Ctrl+C to kill both processes
trap "kill $BACKEND_PID $FRONTEND_PID 2>/dev/null; exit" INT TERM

# Wait for both processes
wait
