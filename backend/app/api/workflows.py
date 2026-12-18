import asyncio
import json
import threading
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Response, status
from fastapi.responses import HTMLResponse, StreamingResponse
from sqlalchemy.orm import Session

from app.agents.nodes import VisionCraftState, initial_agents_state
from app.database.session import SessionLocal, get_db
from app.models.models import (
    AnalysisResult,
    GeneratedFile,
    Project,
    ProjectVersion,
    UploadedAsset,
    User,
    ValidationReport,
    WorkflowExecution,
)
from app.schemas.schemas import (
    GenerateRequest,
    RefineRequest,
    ValidateRequest,
    ValidationReportResponse,
    WorkflowResponse,
)
from app.services.ai_provider import resolve_provider
from app.services.export_service import build_project_zip_bytes
from app.services.nl_edit_service import apply_natural_language_edit
from app.services.preview_builder import build_sandbox_preview_html
from app.services.validation_service import render_and_compare
from app.utils.rate_limit import rate_limit
from app.utils.security import get_current_user
from app.workflows.pipeline import execute_pipeline_sync

router = APIRouter(tags=["Workflows & Generation"])


def _owned_project(db: Session, project_id: str, user_id: str) -> Project:
    proj = (
        db.query(Project)
        .filter(Project.id == project_id, Project.user_id == user_id)
        .first()
    )
    if not proj:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found.")
    return proj


@router.post("/api/generate", response_model=WorkflowResponse, status_code=status.HTTP_202_ACCEPTED)
def start_generation(
    payload: GenerateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: None = Depends(rate_limit("generate_pipeline", max_requests=15, window_seconds=60)),
):
    project = _owned_project(db, payload.project_id, current_user.id)

    asset = (
        db.query(UploadedAsset)
        .filter(UploadedAsset.project_id == project.id)
        .order_by(UploadedAsset.created_at.desc())
        .first()
    )
    if not asset:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Upload a screenshot or capture a URL before generating code.",
        )

    latest_analysis = (
        db.query(AnalysisResult)
        .filter(AnalysisResult.project_id == project.id)
        .order_by(AnalysisResult.created_at.desc())
        .first()
    )

    provider_pref = payload.provider or current_user.preferred_provider
    provider = resolve_provider(provider_pref)

    wf = WorkflowExecution(
        project_id=project.id,
        workflow_type="full_pipeline",
        status="running",
        current_agent="vision_analysis",
        agents_state=initial_agents_state(),
        iteration_count=1,
        max_iterations=payload.max_iterations,
        progress_message="Starting 8-agent LangGraph pipeline...",
        is_demo_mode=provider.is_demo_mode,
    )
    db.add(wf)
    project.status = "analyzing"
    project.is_demo_mode = provider.is_demo_mode
    db.commit()
    db.refresh(wf)

    palette = {}
    opencv_regions = []
    ocr_blocks = []
    if latest_analysis:
        palette = (latest_analysis.vision_analysis or {}).get("palette", {})
        opencv_regions = latest_analysis.opencv_regions or []
        ocr_blocks = latest_analysis.ocr_data or []

    initial_state: VisionCraftState = {
        "project_id": project.id,
        "workflow_id": wf.id,
        "project_name": project.name,
        "prompt_notes": payload.prompt_notes or project.description,
        "provider_preference": provider_pref,
        "is_demo_mode": provider.is_demo_mode,
        "provider_used": provider.name,
        "image_path": asset.storage_path,
        "image_public_url": asset.public_url,
        "viewport_width": project.viewport_width,
        "viewport_height": project.viewport_height,
        "palette": palette,
        "opencv_regions": opencv_regions,
        "ocr_blocks": ocr_blocks,
        "auto_refine": payload.auto_refine,
        "iteration": 1,
        "max_iterations": payload.max_iterations,
        "cancelled": False,
    }

    thread = threading.Thread(
        target=execute_pipeline_sync,
        args=(initial_state,),
        daemon=True,
    )
    thread.start()

    return WorkflowResponse.model_validate(wf)


@router.get("/api/workflows/{workflow_id}", response_model=WorkflowResponse)
def get_workflow_status(
    workflow_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    wf = db.query(WorkflowExecution).filter(WorkflowExecution.id == workflow_id).first()
    if not wf:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Workflow not found.")
    _owned_project(db, wf.project_id, current_user.id)
    return WorkflowResponse.model_validate(wf)


@router.get("/api/workflows/{workflow_id}/stream")
async def stream_workflow_status(
    workflow_id: str,
    current_user: User = Depends(get_current_user),
):
    async def event_generator():
        while True:
            db = SessionLocal()
            try:
                wf = (
                    db.query(WorkflowExecution)
                    .filter(WorkflowExecution.id == workflow_id)
                    .first()
                )
                if not wf:
                    yield f"data: {json.dumps({'error': 'Workflow not found'})}\n\n"
                    break
                proj = (
                    db.query(Project)
                    .filter(Project.id == wf.project_id, Project.user_id == current_user.id)
                    .first()
                )
                if not proj:
                    yield f"data: {json.dumps({'error': 'Unauthorized'})}\n\n"
                    break

                payload = WorkflowResponse.model_validate(wf).model_dump(mode="json")
                yield f"data: {json.dumps(payload)}\n\n"
                if wf.status in ("completed", "failed", "cancelled"):
                    break
            finally:
                db.close()
            await asyncio.sleep(0.5)

    return StreamingResponse(event_generator(), media_type="text/event-stream")


@router.post("/api/workflows/{workflow_id}/cancel", response_model=WorkflowResponse)
def cancel_workflow(
    workflow_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    wf = db.query(WorkflowExecution).filter(WorkflowExecution.id == workflow_id).first()
    if not wf:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Workflow not found.")
    proj = _owned_project(db, wf.project_id, current_user.id)

    wf.cancel_requested = True
    if wf.status in ("queued", "running"):
        wf.status = "cancelled"
        wf.progress_message = "Cancelled by user."
        wf.completed_at = datetime.now(timezone.utc)
        if proj.status == "analyzing":
            proj.status = "uploaded"
            db.add(proj)

    db.add(wf)
    db.commit()
    db.refresh(wf)
    return WorkflowResponse.model_validate(wf)


@router.get("/api/projects/{project_id}/preview", response_class=HTMLResponse)
def get_project_preview_html(
    project_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project = _owned_project(db, project_id, current_user.id)
    files = (
        db.query(GeneratedFile)
        .filter(GeneratedFile.project_id == project.id)
        .all()
    )
    if not files:
        return HTMLResponse(
            "<html><body style='background:#070B14;color:#94A3B8;font-family:sans-serif;display:flex;align-items:center;justify-content:center;height:100vh'>Generate code to inspect the live preview.</body></html>"
        )
    latest_analysis = (
        db.query(AnalysisResult)
        .filter(AnalysisResult.project_id == project.id)
        .order_by(AnalysisResult.created_at.desc())
        .first()
    )
    html = build_sandbox_preview_html(
        files=[{"file_path": f.file_path, "content": f.content} for f in files],
        design_tokens=latest_analysis.design_tokens if latest_analysis else {},
        title=project.name,
    )
    return HTMLResponse(content=html)


@router.post("/api/projects/{project_id}/validate", response_model=ValidationReportResponse)
async def validate_project_visual(
    project_id: str,
    payload: ValidateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: None = Depends(rate_limit("validate_project", max_requests=15, window_seconds=60)),
):
    project = _owned_project(db, project_id, current_user.id)
    asset = (
        db.query(UploadedAsset)
        .filter(UploadedAsset.project_id == project.id)
        .order_by(UploadedAsset.created_at.desc())
        .first()
    )
    files = (
        db.query(GeneratedFile)
        .filter(GeneratedFile.project_id == project.id)
        .all()
    )
    if not asset or not files:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Both a reference screenshot and generated React files are required.",
        )

    latest_analysis = (
        db.query(AnalysisResult)
        .filter(AnalysisResult.project_id == project.id)
        .order_by(AnalysisResult.created_at.desc())
        .first()
    )
    prev_count = (
        db.query(ValidationReport)
        .filter(ValidationReport.project_id == project.id)
        .count()
    )

    try:
        report_data = await render_and_compare(
            project_id=project.id,
            original_image_path=asset.storage_path,
            files=[{"file_path": f.file_path, "content": f.content} for f in files],
            design_tokens=latest_analysis.design_tokens if latest_analysis else {},
            viewport_width=payload.viewport_width or project.viewport_width,
            viewport_height=payload.viewport_height or project.viewport_height,
            iteration=prev_count + 1,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Visual validation failed: {exc}",
        ) from exc

    vr = ValidationReport(
        project_id=project.id,
        version_number=project.current_version,
        iteration=prev_count + 1,
        original_image_url=asset.public_url,
        rendered_image_url=report_data["rendered_image_url"],
        diff_heatmap_url=report_data["diff_heatmap_url"],
        overlay_image_url=report_data["overlay_image_url"],
        ssim_score=report_data["ssim_score"],
        pixel_diff_pct=report_data["pixel_diff_pct"],
        layout_score=report_data["layout_score"],
        mismatches=report_data["mismatches"],
    )
    db.add(vr)
    project.latest_similarity_score = report_data["ssim_score"]
    db.add(project)
    db.commit()
    db.refresh(vr)
    return ValidationReportResponse.model_validate(vr)


@router.post("/api/projects/{project_id}/refine", response_model=dict)
async def refine_project(
    project_id: str,
    payload: RefineRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: None = Depends(rate_limit("refine_project", max_requests=20, window_seconds=60)),
):
    project = _owned_project(db, project_id, current_user.id)
    files_rows = (
        db.query(GeneratedFile)
        .filter(GeneratedFile.project_id == project.id)
        .all()
    )
    if not files_rows:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Generate code first before refining.",
        )

    latest_analysis = (
        db.query(AnalysisResult)
        .filter(AnalysisResult.project_id == project.id)
        .order_by(AnalysisResult.created_at.desc())
        .first()
    )
    design_tokens = latest_analysis.design_tokens if latest_analysis else {}
    current_files = [
        {"file_path": f.file_path, "content": f.content, "language": f.language}
        for f in files_rows
    ]

    instruction = (payload.instruction or "").strip()
    if not instruction and payload.auto_visual_refine:
        instruction = (
            "Refine spacing, card alignment, and surface contrast to closely match the reference screenshot."
        )
    if not instruction:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Provide a natural language instruction or enable auto_visual_refine.",
        )

    result = apply_natural_language_edit(
        instruction=instruction,
        files=current_files,
        design_tokens=design_tokens,
        provider_preference=payload.provider or current_user.preferred_provider,
    )

    updated_files = result["files"]
    db.query(GeneratedFile).filter(GeneratedFile.project_id == project.id).delete()
    for f in updated_files:
        db.add(
            GeneratedFile(
                project_id=project.id,
                file_path=f["file_path"],
                content=f["content"],
                language=f.get("language", "javascript"),
            )
        )

    next_ver = project.current_version + 1
    project.current_version = next_ver
    db.add(
        ProjectVersion(
            project_id=project.id,
            version_number=next_ver,
            label=f"NL Edit v{next_ver}",
            change_summary=result["summary"],
            files_snapshot=updated_files,
            design_tokens=design_tokens,
            similarity_score=project.latest_similarity_score,
        )
    )
    db.commit()

    return {
        "version_number": next_ver,
        "modified_paths": result["modified_paths"],
        "summary": result["summary"],
        "is_demo_mode": result["is_demo_mode"],
        "files": updated_files,
    }


@router.post("/api/projects/{project_id}/export")
def export_project(
    project_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project = _owned_project(db, project_id, current_user.id)
    files = (
        db.query(GeneratedFile)
        .filter(GeneratedFile.project_id == project.id)
        .order_by(GeneratedFile.file_path.asc())
        .all()
    )
    if not files:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No generated files available to export yet.",
        )

    zip_bytes = build_project_zip_bytes(
        project.name,
        [{"file_path": f.file_path, "content": f.content} for f in files],
    )
    safe_name = "".join(c.lower() if c.isalnum() else "-" for c in project.name).strip("-") or "visioncraft-react"
    return Response(
        content=zip_bytes,
        media_type="application/zip",
        headers={
            "Content-Disposition": f'attachment; filename="{safe_name}.zip"'
        },
    )