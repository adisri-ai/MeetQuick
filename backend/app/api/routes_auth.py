from dataclasses import asdict

from fastapi import APIRouter, Depends, HTTPException, Query

from app.api.auth_schemas import (
    AuthResponse,
    LoginRequest,
    PrivateUserResponse,
    PublicProfileResponse,
    RegisterRequest,
    UpdateSettingsRequest,
)
from app.api.dependencies import get_auth_service, get_current_user, get_user_repository
from app.domain.entities import User
from app.domain.interfaces import IUserRepository
from app.services.auth_service import AuthService

router = APIRouter(prefix="/api", tags=["Auth & Users"])


@router.get("/auth/check-username")
async def check_username(
    username: str = Query(..., min_length=3),
    auth_service: AuthService = Depends(get_auth_service),
):
    available = await auth_service.is_username_available(username)
    return {"username": username.lower().strip(), "available": available}


@router.post("/auth/register", response_model=AuthResponse)
async def register(
    req: RegisterRequest,
    auth_service: AuthService = Depends(get_auth_service),
):
    try:
        user, token = await auth_service.register(
            username=req.username,
            email=req.email,
            full_name=req.full_name,
            password=req.password,
            role=req.role,
            qualified_domains=req.qualified_domains,
        )
        return AuthResponse(access_token=token, user=PrivateUserResponse(**asdict(user)))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/auth/login", response_model=AuthResponse)
async def login(
    req: LoginRequest,
    auth_service: AuthService = Depends(get_auth_service),
):
    try:
        user, token = await auth_service.login(req.identifier, req.password)
        return AuthResponse(access_token=token, user=PrivateUserResponse(**asdict(user)))
    except ValueError as e:
        raise HTTPException(status_code=401, detail=str(e))


@router.get("/users/me", response_model=PrivateUserResponse)
async def get_my_profile(current_user: User = Depends(get_current_user)):
    return PrivateUserResponse(**asdict(current_user))


@router.patch("/users/me/settings", response_model=PrivateUserResponse)
async def update_my_settings(
    req: UpdateSettingsRequest,
    current_user: User = Depends(get_current_user),
    auth_service: AuthService = Depends(get_auth_service),
):
    try:
        updated = await auth_service.update_settings(
            user=current_user,
            full_name=req.full_name,
            bio=req.bio,
            qualified_domains=req.qualified_domains,
        )
        return PrivateUserResponse(**asdict(updated))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/users/{username}", response_model=PublicProfileResponse)
async def get_public_profile(
    username: str,
    repo: IUserRepository = Depends(get_user_repository),
):
    user = await repo.get_by_username(username)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    return PublicProfileResponse(**asdict(user))