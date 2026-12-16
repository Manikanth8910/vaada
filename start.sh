#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT_DIR"

echo "1. Starting PostgreSQL container..."
docker compose up -d postgres

if [ -f .env ] && grep -q '^GROQ_API_KEY=.' .env && ! grep -q '^GROQ_API_KEY=your_groq_api_key_here' .env; then
  echo "2. Starting self-hosted Hindsight container..."
  docker compose up -d hindsight
else
  echo "2. Skipping Hindsight Docker (set GROQ_API_KEY in .env to enable live Hindsight container; stats-only fallback stays active)."
fi

echo "3. Starting FastAPI backend on http://localhost:8010 ..."
(cd backend && .venv/bin/uvicorn app.main:app --port 8010) &
BACK_PID=$!

echo "4. Starting Next.js frontend on http://localhost:3000 ..."
(cd frontend && npm run start) &
FRONT_PID=$!

trap 'kill $BACK_PID $FRONT_PID 2>/dev/null || true' EXIT
echo "Vaada is live at http://localhost:3000 (Backend: http://localhost:8010)"
wait
