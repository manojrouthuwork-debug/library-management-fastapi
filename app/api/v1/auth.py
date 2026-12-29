from __future__ import annotations

from fastapi import APIRouter, Depends
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.models import User
from app.schemas.auth import LoginRequest, LoginResponse, TokenResponse
from app.schemas.user import UserResponse
from app.services import auth_service

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post(
    "/login",
    response_model=LoginResponse,
    summary="Log in with JSON username and password",
)
def login_json(
    payload: LoginRequest,
    db: Session = Depends(get_db),
) -> LoginResponse:
    """Authenticate and receive a JWT access token plus user profile."""
    return auth_service.login(db, payload.username, payload.password)


@router.post(
    "/token",
    response_model=TokenResponse,
    summary="OAuth2 token (Swagger Authorize)",
)
def login_oauth2_form(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
) -> TokenResponse:
    """Form-based login for Swagger UI Authorize (DEC-023)."""
    token = auth_service.issue_token(db, form_data.username, form_data.password)
    return TokenResponse(access_token=token, token_type="bearer")


@router.get(
    "/me",
    response_model=UserResponse,
    summary="Current authenticated user",
)
def read_current_user(
    current_user: User = Depends(get_current_user),
) -> UserResponse:
    """Return the profile of the user associated with the bearer token."""
    return UserResponse.model_validate(current_user)