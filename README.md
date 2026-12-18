# VisionCraft AI

> An AI-powered multi-agent platform that converts website screenshots and public URLs into editable React + Tailwind CSS applications using computer vision, multimodal LLMs, LangGraph orchestration, and automated Playwright SSIM visual validation.

---

## Architecture Overview

```mermaid
flowchart LR
    U[Screenshot Upload / Public URL] --> P[OpenCV + RapidOCR + SSRF Guard]
    P --> A1[1. Vision Analysis Agent]
    A1 --> A2[2. Layout Analysis Agent]
    A2 --> A3[3. Style Extraction Agent]
    A3 --> A4[4. Component ID Agent]
    A4 --> A5[5. Asset Analysis Agent]
    A5 --> A6[6. Code Generation Agent]
    A6 --> A7[7. Visual Validation Agent - Playwright & SSIM]
    A7 -->|SSIM below threshold| A8[8. Refinement Agent]
    A8 --> A7
    A7 -->|Validated| E[Studio Preview / Monaco Editor / ZIP Export]
```

## Key Features

- **Screenshot & Public URL Capture**: Drag-and-drop PNG/JPG/JPEG upload or headless Playwright capture of public websites with DNS/IP SSRF protection.
- **Computer Vision & OCR Preprocessing**: OpenCV contour region extraction, k-means palette extraction, and RapidOCR visible text recovery.
- **8-Agent LangGraph Workflow**: Specialized agents with shared state, live status tracking, cancellation, and retry/error handling.
- **Provider Abstraction + Demo Mode**: Supports Google Gemini (`google-genai`) and OpenAI Vision via server-side environment variables, with an explicitly labelled Demo Mode fallback when no API key is configured.
- **Studio Workspace**: Sandboxed live preview (`Desktop`, `Tablet`, `Mobile`), Monaco code editor, component & design token inspectors, and natural language code editing.
- **Visual Comparison & Refinement**: Playwright screenshot capture, `scikit-image` SSIM score, pixel diff %, interactive overlay slider, difference heatmap, and targeted code refinement.
- **Project Versioning & Export**: Full version snapshots with restore support and one-click downloadable Vite + React + Tailwind ZIP archive.

## Technology Stack

- **Frontend**: React 18 (ES6+ JS), Vite, Tailwind CSS, Framer Motion, React Router, Lucide React, Monaco Editor, React Flow
- **Backend**: Python 3.13, FastAPI, Pydantic v2, SQLAlchemy (PostgreSQL / SQLite dev fallback), PyJWT, bcrypt
- **AI & Vision**: LangGraph, `google-genai`, OpenAI SDK, OpenCV, RapidOCR, scikit-image, Playwright

## Local Setup

### 1. Environment Configuration
```bash
cp .env.example .env
# Add GEMINI_API_KEY and/or OPENAI_API_KEY in .env (optional: runs in labelled Demo Mode if omitted)
```

### 2. Backend Setup
```bash
cd backend
python -m venv .venv
# Windows:
.\.venv\Scripts\activate
# macOS/Linux:
# source .venv/bin/activate

pip install -r requirements.txt
playwright install chromium
uvicorn app.main:app --reload --port 8000
```

### 3. Frontend Setup
```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`. API docs are available at `http://localhost:8000/docs`.

## API Endpoints

| Method | Path | Purpose |
|---|---|---|
| `POST` | `/api/auth/register` | Create user account |
| `POST` | `/api/auth/login` | Authenticate and receive JWT |
| `GET` | `/api/projects` | List user projects (search & status filters) |
| `POST` | `/api/projects` | Create project |
| `GET` | `/api/projects/{project_id}` | Project detail, analysis, files, versions, reports |
| `DELETE` | `/api/projects/{project_id}` | Delete project |
| `POST` | `/api/analyze/upload` | Upload screenshot + run OpenCV/OCR preprocessing |
| `POST` | `/api/analyze/url` | Capture public URL safely via Playwright + SSRF guard |
| `POST` | `/api/generate` | Launch 8-agent LangGraph pipeline |
| `GET` | `/api/workflows/{workflow_id}` | Poll workflow & per-agent progress |
| `GET` | `/api/workflows/{workflow_id}/stream` | Server-Sent Events workflow stream |
| `POST` | `/api/workflows/{workflow_id}/cancel` | Cancel running workflow |
| `GET` | `/api/projects/{project_id}/preview` | Isolated HTML preview bundle |
| `PUT` | `/api/projects/{project_id}/files` | Save Monaco editor changes as new version |
| `POST` | `/api/projects/{project_id}/refine` | Natural language edit or visual refinement |
| `POST` | `/api/projects/{project_id}/validate` | Playwright render + SSIM + heatmap comparison |
| `GET` | `/api/projects/{project_id}/versions` | List saved versions |
| `POST` | `/api/projects/{project_id}/versions/{v}/restore` | Restore version snapshot |
| `POST` | `/api/projects/{project_id}/export` | Download standalone Vite React ZIP |
| `GET` | `/health` | Service & provider health check |

## Roadmap
- Cloud object storage adapter (S3 / R2) for multi-instance production scaling
- Multi-page route extraction from multi-screenshot uploads
- Real-time collaborative studio sessions

## License
MIT — see [LICENSE](LICENSE).
