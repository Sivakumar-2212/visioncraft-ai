from typing import Optional
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database.session import get_db
from app.models.models import AnalysisResult, Project, UploadedAsset, User
from app.schemas.schemas import ProjectResponse, UrlAnalyzeRequest
from app.services.image_service import (
    ImageValidationError,
    preprocess_and_analyze_cv,
    run_ocr,
    validate_and_save_upload,
)
from app.services.playwright_service import CaptureError, capture_public_url
from app.utils.rate_limit import rate_limit
from app.utils.security import get_current_user
from app.utils.ssrf import SSRFError, validate_public_url

router = APIRouter(prefix="/api/analyze", tags=["Analyze & Input"])


def _get_or_create_project(
    db: Session,
    user: User,
    project_id: Optional[str],
    name: str,
    description: str,
    source_type: str,
    source_url: Optional[str],
    viewport_width: int,
    viewport_height: int,
) -> Project:
    if project_id:
        project = (
            db.query(Project)
            .filter(Project.id == project_id, Project.user_id == user.id)
            .first()
        )
        if not project:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Project not found.",
            )
        project.source_type = source_type
        project.source_url = source_url
        project.viewport_width = viewport_width
        project.viewport_height = viewport_height
        if description:
            project.description = description
        return project

    project = Project(
        user_id=user.id,
        name=name[:180],
        description=description,
        source_type=source_type,
        source_url=source_url,
        viewport_width=viewport_width,
        viewport_height=viewport_height,
        status="draft",
    )
    db.add(project)
    db.flush()
    return project


@router.post("/upload", response_model=dict)
async def analyze_upload(
    file: UploadFile = File(...),
    project_id: Optional[str] = Form(default=None),
    name: Optional[str] = Form(default=None),
    description: str = Form(default=""),
    viewport_width: int = Form(default=1440),
    viewport_height: int = Form(default=900),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: None = Depends(rate_limit("analyze_upload", max_requests=20, window_seconds=60)),
):
    raw_bytes = await file.read()
    proj_name = (name or file.filename or "Screenshot Project").rsplit(".", 1)[0]

    project = _get_or_create_project(
        db=db,
        user=current_user,
        project_id=project_id,
        name=proj_name,
        description=description,
        source_type="upload",
        source_url=None,
        viewport_width=viewport_width,
        viewport_height=viewport_height,
    )

    try:
        saved = validate_and_save_upload(
            file_bytes=raw_bytes,
            original_filename=file.filename or "screenshot.png",
            content_type=file.content_type or "image/png",
            project_id=project.id,
        )
        cv_info = preprocess_and_analyze_cv(saved["storage_path"], project.id)
        ocr_blocks = run_ocr(cv_info["preprocessed_path"])
    except ImageValidationError as exc:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    asset = UploadedAsset(
        project_id=project.id,
        filename=saved["filename"],
        original_filename=saved["original_filename"],
        mime_type=saved["mime_type"],
        file_size=saved["file_size"],
        width=saved["width"],
        height=saved["height"],
        storage_path=saved["storage_path"],
        public_url=saved["public_url"],
    )
    db.add(asset)

    analysis = AnalysisResult(
        project_id=project.id,
        preprocessed_image_url=cv_info["preprocessed_url"],
        ocr_data=ocr_blocks,
        opencv_regions=cv_info["regions"],
        vision_analysis={"palette": cv_info["palette"]},
        layout_analysis={},
        design_tokens={},
        component_tree={},
        asset_plan={},
        provider_used="opencv+rapidocr",
    )
    db.add(analysis)

    project.thumbnail_url = saved["public_url"]
    project.status = "uploaded"
    db.commit()
    db.refresh(project)
    db.refresh(asset)

    return {
        "project": ProjectResponse.model_validate(project).model_dump(mode="json"),
        "asset": {
            "id": asset.id,
            "filename": asset.original_filename,
            "width": asset.width,
            "height": asset.height,
            "public_url": asset.public_url,
            "mime_type": asset.mime_type,
        },
        "preprocess": {
            "preprocessed_url": cv_info["preprocessed_url"],
            "palette": cv_info["palette"],
            "regions_count": len(cv_info["regions"]),
            "regions": cv_info["regions"],
            "ocr_count": len(ocr_blocks),
            "ocr_blocks": ocr_blocks[:40],
        },
    }


@router.post("/url", response_model=dict)
async def analyze_url(
    payload: UrlAnalyzeRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: None = Depends(rate_limit("analyze_url", max_requests=10, window_seconds=60)),
):
    settings = get_settings()
    if not settings.ALLOW_URL_CAPTURE:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="URL capture is disabled on this server.",
        )

    try:
        cleaned_url = validate_public_url(payload.url)
    except SSRFError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    proj_name = payload.name or cleaned_url.replace("https://", "").replace("http://", "").split("/")[0]
    project = _get_or_create_project(
        db=db,
        user=current_user,
        project_id=payload.project_id,
        name=proj_name,
        description=payload.description,
        source_type="url",
        source_url=cleaned_url,
        viewport_width=payload.viewport_width,
        viewport_height=payload.viewport_height,
    )

    try:
        captured = await capture_public_url(
            cleaned_url,
            payload.viewport_width,
            payload.viewport_height,
            project.id,
        )
        cv_info = preprocess_and_analyze_cv(captured["storage_path"], project.id)
        ocr_blocks = run_ocr(cv_info["preprocessed_path"])
    except SSRFError as exc:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except CaptureError as exc:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc

    asset = UploadedAsset(
        project_id=project.id,
        filename=captured["filename"],
        original_filename=captured["original_filename"],
        mime_type=captured["mime_type"],
        file_size=captured["file_size"],
        width=captured["width"],
        height=captured["height"],
        storage_path=captured["storage_path"],
        public_url=captured["public_url"],
        source_url=cleaned_url,
    )
    db.add(asset)

    analysis = AnalysisResult(
        project_id=project.id,
        preprocessed_image_url=cv_info["preprocessed_url"],
        ocr_data=ocr_blocks,
        opencv_regions=cv_info["regions"],
        vision_analysis={
            "palette": cv_info["palette"],
            "page_title": captured.get("page_title", ""),
        },
        layout_analysis={},
        design_tokens={},
        component_tree={},
        asset_plan={},
        provider_used="playwright+opencv+rapidocr",
    )
    db.add(analysis)

    project.thumbnail_url = captured["public_url"]
    project.status = "uploaded"
    db.commit()
    db.refresh(project)
    db.refresh(asset)

    return {
        "project": ProjectResponse.model_validate(project).model_dump(mode="json"),
        "asset": {
            "id": asset.id,
            "filename": asset.original_filename,
            "width": asset.width,
            "height": asset.height,
            "public_url": asset.public_url,
            "source_url": cleaned_url,
        },
        "preprocess": {
            "preprocessed_url": cv_info["preprocessed_url"],
            "palette": cv_info["palette"],
            "regions_count": len(cv_info["regions"]),
            "regions": cv_info["regions"],
            "ocr_count": len(ocr_blocks),
            "ocr_blocks": ocr_blocks[:40],
        },
    }
