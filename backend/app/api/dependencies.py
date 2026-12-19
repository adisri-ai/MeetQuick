# backend/app/api/dependencies.py
from functools import lru_cache
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.config import settings
from app.core.security import decode_access_token
from app.domain.entities import User, UserRole
from app.domain.interfaces import IUserRepository
from app.domain.queue_interface import ITicketQueue
from app.infrastructure.agent_dispatcher import LiveKitAgentDispatcher
from app.infrastructure.livekit_adapter import LiveKitMediaAdapter
from app.infrastructure.matching_strategies import DomainFirstMatchingStrategy
from app.infrastructure.memory_repo import InMemoryTicketRepository
from app.infrastructure.postgres_db import PostgresDatabase
from app.infrastructure.postgres_repos import PostgresTicketRepository, PostgresUserRepository
from app.infrastructure.redis_queue import InMemoryTicketQueue, RedisTicketQueue
from app.infrastructure.user_repo import InMemoryUserRepository
from app.services.auth_service import AuthService
from app.services.ticket_service import TicketService

bearer_scheme = HTTPBearer()


@lru_cache()
def get_postgres_db() -> PostgresDatabase:
    return PostgresDatabase(settings.database_url)


@lru_cache()
def get_ticket_queue() -> ITicketQueue:
    if settings.use_redis:
        return RedisTicketQueue(settings.redis_url)
    return InMemoryTicketQueue()


@lru_cache()
def get_user_repository() -> IUserRepository:
    if settings.use_postgres:
        return PostgresUserRepository(get_postgres_db())
    return InMemoryUserRepository()


@lru_cache()
def get_ticket_repository():
    if settings.use_postgres:
        return PostgresTicketRepository(get_postgres_db())
    return InMemoryTicketRepository()


@lru_cache()
def get_media_provider() -> LiveKitMediaAdapter:
    return LiveKitMediaAdapter(
        url=settings.livekit_url,
        api_key=settings.livekit_api_key,
        api_secret=settings.livekit_api_secret,
    )


@lru_cache()
def get_agent_dispatcher() -> LiveKitAgentDispatcher:
    return LiveKitAgentDispatcher(
        url=settings.livekit_url,
        api_key=settings.livekit_api_key,
        api_secret=settings.livekit_api_secret,
    )


def get_ticket_service() -> TicketService:
    return TicketService(
        repo=get_ticket_repository(),
        media_provider=get_media_provider(),
        matching_strategy=DomainFirstMatchingStrategy(),
        agent_dispatcher=get_agent_dispatcher(),
        queue=get_ticket_queue(),
    )


def get_auth_service(
    repo: IUserRepository = Depends(get_user_repository),
) -> AuthService:
    return AuthService(repo)


async def get_current_user(
    creds: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    repo: IUserRepository = Depends(get_user_repository),
) -> User:
    try:
        payload = decode_access_token(creds.credentials)
        user_id: str = payload.get("sub", "")
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired authentication token",
        )
    user = await repo.get_by_id(user_id)
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")
    return user


def require_role(required_role: UserRole):
    async def role_checker(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role != required_role:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access denied: requires {required_role.value} role",
            )
        return current_user
    return role_checker