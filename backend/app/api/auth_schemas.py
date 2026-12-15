from pydantic import BaseModel, EmailStr
from typing import Optional
from app.domain.entities import DomainCategory, UserRole


class RegisterRequest(BaseModel):
    username: str
    email: EmailStr
    full_name: str
    password: str
    role: UserRole
    qualified_domains: Optional[list[DomainCategory]] = None


class LoginRequest(BaseModel):
    identifier: str  # Accepts username or email
    password: str


class UpdateSettingsRequest(BaseModel):
    full_name: Optional[str] = None
    bio: Optional[str] = None
    qualified_domains: Optional[list[DomainCategory]] = None


class PrivateUserResponse(BaseModel):
    id: str
    username: str
    email: str
    full_name: str
    role: UserRole
    bio: str
    qualified_domains: list[DomainCategory]


class PublicProfileResponse(BaseModel):
    username: str
    full_name: str
    role: UserRole
    bio: str
    qualified_domains: list[DomainCategory]


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: PrivateUserResponse