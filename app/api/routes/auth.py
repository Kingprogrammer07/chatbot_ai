"""Auth route — single password login that returns a JWT for admin SPA."""
from __future__ import annotations

import hmac

from fastapi import APIRouter, Depends, HTTPException, status

from app.api.dependencies import auth_dep, settings_dep
from app.core.config import Settings
from app.core.security import create_access_token
from app.schemas.auth import LoginRequest, TokenResponse

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])


@router.post("/login", response_model=TokenResponse)
async def login(
    payload: LoginRequest, settings: Settings = Depends(settings_dep)
) -> TokenResponse:
    user_ok = hmac.compare_digest(payload.username, settings.ADMIN_USERNAME)
    pass_ok = hmac.compare_digest(payload.password, settings.ADMIN_PASSWORD)
    if not (user_ok and pass_ok):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials",
        )
    token = create_access_token(subject=settings.ADMIN_USERNAME)
    return TokenResponse(
        access_token=token,
        expires_in=settings.JWT_EXPIRE_MINUTES * 60,
    )


@router.get("/me")
async def me(claims: dict = Depends(auth_dep)) -> dict:
    return {"sub": claims.get("sub"), "exp": claims.get("exp")}
