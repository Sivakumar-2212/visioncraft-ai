# Deployment Guide

VisionCraft AI splits cleanly into a static React SPA (Vercel) and a FastAPI + Playwright + LangGraph API service (Render / Railway / Fly.io) backed by managed PostgreSQL (Neon / Supabase).

## 1. PostgreSQL (Neon)
1. Create a PostgreSQL database on Neon.
2. Copy the connection string using `postgresql+psycopg://...` format into `DATABASE_URL`.
3. SQLAlchemy automatically initializes tables on startup via `init_db()`.

## 2. Backend (Render / Docker)
1. Use `backend/Dockerfile` (which installs Chromium + OS libs required for Playwright).
2. Configure environment variables:
   - `APP_ENV=production`
   - `DEBUG=false`
   - `SECRET_KEY=<long random hex>`
   - `DATABASE_URL=<neon postgres url>`
   - `GEMINI_API_KEY=<your key>` (and/or `OPENAI_API_KEY`)
   - `FRONTEND_URL=https://your-app.vercel.app`
   - `BACKEND_CORS_ORIGINS=["https://your-app.vercel.app"]`
3. Health check path: `GET /health`.

## 3. Frontend (Vercel)
1. Set root directory to `frontend`.
2. Build command: `npm run build` · Output directory: `dist`.
3. Environment variable: `VITE_API_BASE_URL=https://your-backend.onrender.com`.
