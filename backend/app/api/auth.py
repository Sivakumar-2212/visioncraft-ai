from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database.session import get_db
from app.models.models import User
from app.schemas.schemas import (
    AuthResponse,
    LoginRequest,
    ProviderStatusResponse,
    RegisterRequest,
    UpdatePreferencesRequest,
    UserResponse,
)
from app.utils.rate_limit import rate_limit
from app.utils.security import (
    create_access_token,
    get_current_user,
    hash_password,
    verify_password,
)

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def register(
    payload: RegisterRequest,
    db: Session = Depends(get_db),
    _: None = Depends(rate_limit("auth_register", max_requests=15, window_seconds=60)),
):
    normalized_email = payload.email.lower().strip()
    existing = db.query(User).filter(User.email == normalized_email).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    user = User(
        email=normalized_email,
        full_name=payload.full_name.strip(),
        hashed_password=hash_password(payload.password),
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    token = create_access_token(user.id, user.email)
    return AuthResponse(access_token=token, user=UserResponse.model_validate(user))


@router.post("/login", response_model=AuthResponse)
def login(
    payload: LoginRequest,
    db: Session = Depends(get_db),
    _: None = Depends(rate_limit("auth_login", max_requests=25, window_seconds=60)),
):
    normalized_email = payload.email.lower().strip()
    user = db.query(User).filter(User.email == normalized_email).first()
    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    token = create_access_token(user.id, user.email)
    return AuthResponse(access_token=token, user=UserResponse.model_validate(user))


@router.get("/me", response_model=UserResponse)
def get_me(current_user: User = Depends(get_current_user)):
    return UserResponse.model_validate(current_user)


@router.put("/preferences", response_model=UserResponse)
def update_preferences(
    payload: UpdatePreferencesRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if payload.full_name is not None:
        current_user.full_name = payload.full_name.strip()
    if payload.preferred_theme is not None:
        current_user.preferred_theme = payload.preferred_theme
    if payload.preferred_provider is not None:
        current_user.preferred_provider = payload.preferred_provider
    if payload.auto_refine_default is not None:
        current_user.auto_refine_default = payload.auto_refine_default

    db.add(current_user)
    db.commit()
    db.refresh(current_user)
    return UserResponse.model_validate(current_user)


@router.get("/providers", response_model=ProviderStatusResponse)
def get_provider_status(current_user: User = Depends(get_current_user)):
    settings = get_settings()
    return ProviderStatusResponse(
        default_provider=current_user.preferred_provider or settings.DEFAULT_AI_PROVIDER,
        gemini_configured=bool(settings.GEMINI_API_KEY.strip()),
        openai_configured=bool(settings.OPENAI_API_KEY.strip()),
        gemini_model=settings.GEMINI_VISION_MODEL,
        openai_model=settings.OPENAI_VISION_MODEL,
    )
