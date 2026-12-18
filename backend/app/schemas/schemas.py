from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, EmailStr, Field


# --- Auth & User ---
class RegisterRequest(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=120)
    password: str = Field(min_length=8, max_length=128)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class UserResponse(BaseModel):
    id: str
    email: str
    full_name: str
    preferred_theme: str
    preferred_provider: str
    auto_refine_default: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


class UpdatePreferencesRequest(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    preferred_theme: Optional[str] = Field(default=None, pattern="^(dark|light)$")
    preferred_provider: Optional[str] = Field(default=None, pattern="^(gemini|openai|demo)$")
    auto_refine_default: Optional[bool] = None


class ProviderStatusResponse(BaseModel):
    default_provider: str
    gemini_configured: bool
    openai_configured: bool
    gemini_model: str
    openai_model: str
    demo_mode_available: bool = True


# --- Projects ---
class CreateProjectRequest(BaseModel):
    name: str = Field(min_length=1, max_length=180)
    description: str = Field(default="", max_length=2000)
    source_type: str = Field(default="upload", pattern="^(upload|url)$")
    source_url: Optional[str] = Field(default=None, max_length=2048)
    viewport_width: int = Field(default=1440, ge=320, le=3840)
    viewport_height: int = Field(default=900, ge=320, le=4320)


class ProjectResponse(BaseModel):
    id: str
    user_id: str
    name: str
    description: str
    source_type: str
    source_url: Optional[str] = None
    viewport_width: int
    viewport_height: int
    status: str
    thumbnail_url: Optional[str] = None
    current_version: int
    latest_similarity_score: Optional[float] = None
    is_demo_mode: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class UrlAnalyzeRequest(BaseModel):
    url: str = Field(min_length=4, max_length=2048)
    project_id: Optional[str] = None
    name: Optional[str] = Field(default=None, max_length=180)
    description: str = Field(default="", max_length=2000)
    viewport_width: int = Field(default=1440, ge=320, le=3840)
    viewport_height: int = Field(default=900, ge=320, le=4320)


# --- Workflows & Generation ---
class GenerateRequest(BaseModel):
    project_id: str
    prompt_notes: str = Field(default="", max_length=2000)
    provider: Optional[str] = Field(default=None, pattern="^(gemini|openai|demo)$")
    auto_refine: bool = True
    max_iterations: int = Field(default=2, ge=1, le=5)


class AgentStatusItem(BaseModel):
    id: str
    name: str
    role: str
    status: str  # pending | running | completed | failed | skipped
    summary: str = ""
    duration_ms: Optional[int] = None


class WorkflowResponse(BaseModel):
    id: str
    project_id: str
    workflow_type: str
    status: str
    current_agent: Optional[str] = None
    agents_state: List[Dict[str, Any]]
    iteration_count: int
    max_iterations: int
    progress_message: str
    error_message: Optional[str] = None
    is_demo_mode: bool
    started_at: datetime
    completed_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


# --- Files, Versions, Refinement ---
class FileItem(BaseModel):
    file_path: str = Field(min_length=1, max_length=255)
    content: str
    language: str = "javascript"


class UpdateFilesRequest(BaseModel):
    files: List[FileItem]
    version_label: Optional[str] = Field(default=None, max_length=120)


class RefineRequest(BaseModel):
    instruction: Optional[str] = Field(default=None, max_length=2000)
    auto_visual_refine: bool = False
    max_iterations: int = Field(default=2, ge=1, le=5)
    provider: Optional[str] = Field(default=None, pattern="^(gemini|openai|demo)$")


class ValidateRequest(BaseModel):
    viewport_width: Optional[int] = Field(default=None, ge=320, le=3840)
    viewport_height: Optional[int] = Field(default=None, ge=320, le=4320)


class VersionResponse(BaseModel):
    id: str
    project_id: str
    version_number: int
    label: str
    change_summary: str
    similarity_score: Optional[float] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class ValidationReportResponse(BaseModel):
    id: str
    project_id: str
    version_number: int
    iteration: int
    original_image_url: str
    rendered_image_url: str
    diff_heatmap_url: str
    overlay_image_url: str
    ssim_score: float
    pixel_diff_pct: float
    layout_score: float
    mismatches: List[Dict[str, Any]]
    created_at: datetime

    model_config = {"from_attributes": True}
