from contextlib import asynccontextmanager
from datetime import datetime, timezone

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.api.analyze import router as analyze_router
from app.api.auth import router as auth_router
from app.api.projects import router as projects_router
from app.api.workflows import router as workflows_router
from app.config import get_settings
from app.database.session import SessionLocal, init_db
from app.models.models import Project, WorkflowExecution


@asynccontextmanager
async def lifespan(_: FastAPI):
    settings = get_settings()
    settings.ensure_directories()
    init_db()

    db = SessionLocal()
    try:
        stale_wfs = (
            db.query(WorkflowExecution)
            .filter(WorkflowExecution.status.in_(["queued", "running"]))
            .all()
        )
        for wf in stale_wfs:
            wf.status = "failed"
            wf.error_message = "Server reloaded or restarted before workflow completed."
            wf.progress_message = "Interrupted by server restart."
            wf.completed_at = datetime.now(timezone.utc)
            db.add(wf)

        stale_projects = (
            db.query(Project)
            .filter(Project.status == "analyzing")
            .all()
        )
        for proj in stale_projects:
            proj.status = "uploaded"
            db.add(proj)

        if stale_wfs or stale_projects:
            db.commit()
    finally:
        db.close()

    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="VisionCraft AI API",
        description="Multi-Agent AI-Powered UI Reverse Engineering & React Code Generation Studio",
        version="1.0.0",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.BACKEND_CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    settings.ensure_directories()
    app.mount(
        "/storage",
        StaticFiles(directory=str(settings.storage_root)),
        name="storage",
    )

    app.include_router(auth_router)
    app.include_router(projects_router)
    app.include_router(analyze_router)
    app.include_router(workflows_router)

    @app.get("/health", tags=["System"])
    def health():
        return {
            "status": "ok",
            "service": settings.APP_NAME,
            "environment": settings.APP_ENV,
            "gemini_configured": bool(settings.GEMINI_API_KEY.strip()),
            "openai_configured": bool(settings.OPENAI_API_KEY.strip()),
        }

    return app


app = create_app()