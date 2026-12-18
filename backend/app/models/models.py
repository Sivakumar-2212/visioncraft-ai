import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
)
from sqlalchemy.orm import relationship

from app.database.session import Base


def _uuid() -> str:
    return str(uuid.uuid4())


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id = Column(String(36), primary_key=True, default=_uuid)
    email = Column(String(255), unique=True, nullable=False, index=True)
    full_name = Column(String(120), nullable=False)
    hashed_password = Column(String(255), nullable=False)
    preferred_theme = Column(String(20), default="dark", nullable=False)
    preferred_provider = Column(String(30), default="gemini", nullable=False)
    auto_refine_default = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)

    projects = relationship("Project", back_populates="owner", cascade="all, delete-orphan")


class Project(Base):
    __tablename__ = "projects"

    id = Column(String(36), primary_key=True, default=_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(180), nullable=False)
    description = Column(Text, default="", nullable=False)
    source_type = Column(String(20), default="upload", nullable=False)  # upload | url
    source_url = Column(String(2048), nullable=True)
    viewport_width = Column(Integer, default=1440, nullable=False)
    viewport_height = Column(Integer, default=900, nullable=False)
    status = Column(String(32), default="draft", nullable=False)  # draft | uploaded | analyzing | ready | failed
    thumbnail_url = Column(String(512), nullable=True)
    current_version = Column(Integer, default=1, nullable=False)
    latest_similarity_score = Column(Float, nullable=True)
    is_demo_mode = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False)

    owner = relationship("User", back_populates="projects")
    assets = relationship("UploadedAsset", back_populates="project", cascade="all, delete-orphan")
    analyses = relationship("AnalysisResult", back_populates="project", cascade="all, delete-orphan")
    workflows = relationship("WorkflowExecution", back_populates="project", cascade="all, delete-orphan")
    files = relationship("GeneratedFile", back_populates="project", cascade="all, delete-orphan")
    versions = relationship("ProjectVersion", back_populates="project", cascade="all, delete-orphan")
    validations = relationship("ValidationReport", back_populates="project", cascade="all, delete-orphan")


class UploadedAsset(Base):
    __tablename__ = "uploaded_assets"

    id = Column(String(36), primary_key=True, default=_uuid)
    project_id = Column(String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    filename = Column(String(255), nullable=False)
    original_filename = Column(String(255), nullable=False)
    mime_type = Column(String(100), nullable=False)
    file_size = Column(Integer, nullable=False)
    width = Column(Integer, nullable=False)
    height = Column(Integer, nullable=False)
    storage_path = Column(String(512), nullable=False)
    public_url = Column(String(512), nullable=False)
    source_url = Column(String(2048), nullable=True)
    created_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)

    project = relationship("Project", back_populates="assets")


class AnalysisResult(Base):
    __tablename__ = "analysis_results"

    id = Column(String(36), primary_key=True, default=_uuid)
    project_id = Column(String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    preprocessed_image_url = Column(String(512), nullable=True)
    ocr_data = Column(JSON, default=list, nullable=False)
    opencv_regions = Column(JSON, default=list, nullable=False)
    vision_analysis = Column(JSON, default=dict, nullable=False)
    layout_analysis = Column(JSON, default=dict, nullable=False)
    design_tokens = Column(JSON, default=dict, nullable=False)
    component_tree = Column(JSON, default=dict, nullable=False)
    asset_plan = Column(JSON, default=dict, nullable=False)
    is_demo_mode = Column(Boolean, default=False, nullable=False)
    provider_used = Column(String(40), default="demo", nullable=False)
    created_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)

    project = relationship("Project", back_populates="analyses")


class WorkflowExecution(Base):
    __tablename__ = "workflow_executions"

    id = Column(String(36), primary_key=True, default=_uuid)
    project_id = Column(String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    workflow_type = Column(String(40), default="full_pipeline", nullable=False)
    status = Column(String(32), default="queued", nullable=False)  # queued | running | completed | failed | cancelled
    current_agent = Column(String(80), nullable=True)
    agents_state = Column(JSON, default=list, nullable=False)
    iteration_count = Column(Integer, default=0, nullable=False)
    max_iterations = Column(Integer, default=3, nullable=False)
    progress_message = Column(String(255), default="", nullable=False)
    error_message = Column(Text, nullable=True)
    cancel_requested = Column(Boolean, default=False, nullable=False)
    is_demo_mode = Column(Boolean, default=False, nullable=False)
    started_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)
    completed_at = Column(DateTime(timezone=True), nullable=True)

    project = relationship("Project", back_populates="workflows")


class GeneratedFile(Base):
    __tablename__ = "generated_files"

    id = Column(String(36), primary_key=True, default=_uuid)
    project_id = Column(String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    file_path = Column(String(255), nullable=False)
    content = Column(Text, nullable=False)
    language = Column(String(40), default="javascript", nullable=False)
    updated_at = Column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False)

    project = relationship("Project", back_populates="files")


class ProjectVersion(Base):
    __tablename__ = "project_versions"

    id = Column(String(36), primary_key=True, default=_uuid)
    project_id = Column(String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    version_number = Column(Integer, nullable=False)
    label = Column(String(120), nullable=False)
    change_summary = Column(Text, default="", nullable=False)
    files_snapshot = Column(JSON, default=list, nullable=False)
    design_tokens = Column(JSON, default=dict, nullable=False)
    similarity_score = Column(Float, nullable=True)
    created_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)

    project = relationship("Project", back_populates="versions")


class ValidationReport(Base):
    __tablename__ = "validation_reports"

    id = Column(String(36), primary_key=True, default=_uuid)
    project_id = Column(String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    version_number = Column(Integer, default=1, nullable=False)
    iteration = Column(Integer, default=1, nullable=False)
    original_image_url = Column(String(512), nullable=False)
    rendered_image_url = Column(String(512), nullable=False)
    diff_heatmap_url = Column(String(512), nullable=False)
    overlay_image_url = Column(String(512), nullable=False)
    ssim_score = Column(Float, nullable=False)
    pixel_diff_pct = Column(Float, nullable=False)
    layout_score = Column(Float, nullable=False)
    mismatches = Column(JSON, default=list, nullable=False)
    created_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)

    project = relationship("Project", back_populates="validations")
