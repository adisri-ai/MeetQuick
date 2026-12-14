# backend/app/api/dependencies.py
from functools import lru_cache
from app.core.config import settings
from app.infrastructure.agent_dispatcher import LiveKitAgentDispatcher
from app.infrastructure.livekit_adapter import LiveKitMediaAdapter
from app.infrastructure.matching_strategies import DomainFirstMatchingStrategy
from app.infrastructure.memory_repo import InMemoryTicketRepository
from app.services.ticket_service import TicketService


@lru_cache
def get_ticket_repository() -> InMemoryTicketRepository:
    return InMemoryTicketRepository()


@lru_cache
def get_media_provider() -> LiveKitMediaAdapter:
    return LiveKitMediaAdapter(
        url=settings.livekit_url,
        api_key=settings.livekit_api_key,
        api_secret=settings.livekit_api_secret,
    )


@lru_cache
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
    )