from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.models import (
    AnalysisResult,
    GeneratedFile,
    Project,
    ProjectVersion,
    User,
    ValidationReport,
    WorkflowExecution,
)
from app.schemas.schemas import (
    CreateProjectRequest,
    FileItem,
    ProjectResponse,
    UpdateFilesRequest,
    ValidationReportResponse,
    VersionResponse,
    WorkflowResponse,
)
from app.utils.security import get_current_user
from app.utils.ssrf import SSRFError, validate_public_url

router = APIRouter(prefix="/api/projects", tags=["Projects"])


def _get_owned_project(db: Session, project_id: str, user_id: str) -> Project:
    project = (
        db.query(Project)
        .filter(Project.id == project_id, Project.user_id == user_id)
        .first()
    )
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found.",
        )
    return project


@router.get("", response_model=List[ProjectResponse])
def list_projects(
    search: Optional[str] = Query(default=None),
    status_filter: Optional[str] = Query(default=None, alias="status"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(Project).filter(Project.user_id == current_user.id)
    if status_filter and status_filter != "all":
        query = query.filter(Project.status == status_filter)
    if search:
        term = f"%{search.strip()}%"
        query = query.filter(
            (Project.name.ilike(term)) | (Project.description.ilike(term))
        )
    projects = query.order_by(Project.updated_at.desc()).all()
    return [ProjectResponse.model_validate(p) for p in projects]


@router.post("", response_model=ProjectResponse, status_code=status.HTTP_201_CREATED)
def create_project(
    payload: CreateProjectRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    cleaned_url = None
    if payload.source_type == "url" and payload.source_url:
        try:
            cleaned_url = validate_public_url(payload.source_url)
        except SSRFError as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(exc),
            ) from exc

    project = Project(
        user_id=current_user.id,
        name=payload.name.strip(),
        description=payload.description.strip(),
        source_type=payload.source_type,
        source_url=cleaned_url,
        viewport_width=payload.viewport_width,
        viewport_height=payload.viewport_height,
        status="draft",
    )
    db.add(project)
    db.commit()
    db.refresh(project)
    return ProjectResponse.model_validate(project)


@router.get("/{project_id}", response_model=dict)
def get_project_detail(
    project_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project = _get_owned_project(db, project_id, current_user.id)
    latest_analysis = (
        db.query(AnalysisResult)
        .filter(AnalysisResult.project_id == project.id)
        .order_by(AnalysisResult.created_at.desc())
        .first()
    )
    latest_workflow = (
        db.query(WorkflowExecution)
        .filter(WorkflowExecution.project_id == project.id)
        .order_by(WorkflowExecution.started_at.desc())
        .first()
    )
    files = (
        db.query(GeneratedFile)
        .filter(GeneratedFile.project_id == project.id)
        .order_by(GeneratedFile.file_path.asc())
        .all()
    )
    versions = (
        db.query(ProjectVersion)
        .filter(ProjectVersion.project_id == project.id)
        .order_by(ProjectVersion.version_number.desc())
        .all()
    )
    validations = (
        db.query(ValidationReport)
        .filter(ValidationReport.project_id == project.id)
        .order_by(ValidationReport.created_at.desc())
        .all()
    )
    assets = sorted(project.assets, key=lambda a: a.created_at, reverse=True)

    return {
        "project": ProjectResponse.model_validate(project).model_dump(mode="json"),
        "assets": [
            {
                "id": a.id,
                "filename": a.original_filename,
                "mime_type": a.mime_type,
                "file_size": a.file_size,
                "width": a.width,
                "height": a.height,
                "public_url": a.public_url,
                "source_url": a.source_url,
                "created_at": a.created_at.isoformat(),
            }
            for a in assets
        ],
        "analysis": (
            {
                "id": latest_analysis.id,
                "preprocessed_image_url": latest_analysis.preprocessed_image_url,
                "ocr_data": latest_analysis.ocr_data,
                "opencv_regions": latest_analysis.opencv_regions,
                "vision_analysis": latest_analysis.vision_analysis,
                "layout_analysis": latest_analysis.layout_analysis,
                "design_tokens": latest_analysis.design_tokens,
                "component_tree": latest_analysis.component_tree,
                "asset_plan": latest_analysis.asset_plan,
                "is_demo_mode": latest_analysis.is_demo_mode,
                "provider_used": latest_analysis.provider_used,
            }
            if latest_analysis
            else None
        ),
        "latest_workflow": (
            WorkflowResponse.model_validate(latest_workflow).model_dump(mode="json")
            if latest_workflow
            else None
        ),
        "files": [
            {
                "file_path": f.file_path,
                "content": f.content,
                "language": f.language,
            }
            for f in files
        ],
        "versions": [
            VersionResponse.model_validate(v).model_dump(mode="json") for v in versions
        ],
        "validations": [
            ValidationReportResponse.model_validate(r).model_dump(mode="json")
            for r in validations
        ],
    }


@router.delete("/{project_id}", status_code=status.HTTP_200_OK)
def delete_project(
    project_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project = _get_owned_project(db, project_id, current_user.id)
    db.delete(project)
    db.commit()
    return {"deleted": True, "project_id": project_id}


@router.get("/{project_id}/files", response_model=List[FileItem])
def get_project_files(
    project_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project = _get_owned_project(db, project_id, current_user.id)
    files = (
        db.query(GeneratedFile)
        .filter(GeneratedFile.project_id == project.id)
        .order_by(GeneratedFile.file_path.asc())
        .all()
    )
    return [
        FileItem(file_path=f.file_path, content=f.content, language=f.language)
        for f in files
    ]


@router.put("/{project_id}/files", response_model=dict)
def update_project_files(
    project_id: str,
    payload: UpdateFilesRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project = _get_owned_project(db, project_id, current_user.id)

    db.query(GeneratedFile).filter(GeneratedFile.project_id == project.id).delete()
    snapshot = []
    for item in payload.files:
        clean_path = item.file_path.lstrip("/").replace("..", "")
        gf = GeneratedFile(
            project_id=project.id,
            file_path=clean_path,
            content=item.content,
            language=item.language,
        )
        db.add(gf)
        snapshot.append(
            {"file_path": clean_path, "content": item.content, "language": item.language}
        )

    next_version = project.current_version + 1
    project.current_version = next_version

    latest_analysis = (
        db.query(AnalysisResult)
        .filter(AnalysisResult.project_id == project.id)
        .order_by(AnalysisResult.created_at.desc())
        .first()
    )
    version = ProjectVersion(
        project_id=project.id,
        version_number=next_version,
        label=payload.version_label or f"Manual edit v{next_version}",
        change_summary="Saved manual edits from Studio code editor",
        files_snapshot=snapshot,
        design_tokens=latest_analysis.design_tokens if latest_analysis else {},
        similarity_score=project.latest_similarity_score,
    )
    db.add(version)
    db.commit()
    return {"saved": True, "version_number": next_version, "file_count": len(snapshot)}


@router.get("/{project_id}/versions", response_model=List[VersionResponse])
def list_versions(
    project_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project = _get_owned_project(db, project_id, current_user.id)
    versions = (
        db.query(ProjectVersion)
        .filter(ProjectVersion.project_id == project.id)
        .order_by(ProjectVersion.version_number.desc())
        .all()
    )
    return [VersionResponse.model_validate(v) for v in versions]


@router.post("/{project_id}/versions/{version_number}/restore", response_model=dict)
def restore_version(
    project_id: str,
    version_number: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project = _get_owned_project(db, project_id, current_user.id)
    target = (
        db.query(ProjectVersion)
        .filter(
            ProjectVersion.project_id == project.id,
            ProjectVersion.version_number == version_number,
        )
        .first()
    )
    if not target:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Requested version not found.",
        )

    db.query(GeneratedFile).filter(GeneratedFile.project_id == project.id).delete()
    for item in target.files_snapshot:
        db.add(
            GeneratedFile(
                project_id=project.id,
                file_path=item["file_path"],
                content=item["content"],
                language=item.get("language", "javascript"),
            )
        )

    next_version = project.current_version + 1
    project.current_version = next_version
    restored = ProjectVersion(
        project_id=project.id,
        version_number=next_version,
        label=f"Restored from v{version_number}",
        change_summary=f"Restored file snapshot from v{version_number} ({target.label})",
        files_snapshot=target.files_snapshot,
        design_tokens=target.design_tokens,
        similarity_score=target.similarity_score,
    )
    db.add(restored)
    db.commit()
    return {"restored": True, "new_version": next_version}
