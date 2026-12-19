# backend/app/domain/queue_interface.py
from abc import ABC, abstractmethod
from typing import AsyncIterator, List
from app.domain.entities import DomainCategory, Ticket


class ITicketQueue(ABC):
    @abstractmethod
    async def fanout_ticket(self, ticket: Ticket) -> None:
        """Add escalated ticket to domain cache and broadcast ticket_added."""

    @abstractmethod
    async def evict_ticket(self, ticket_id: str, category: DomainCategory) -> None:
        """Remove accepted/resolved ticket from domain cache and broadcast ticket_removed."""

    @abstractmethod
    async def get_cached_ticket_ids(
        self, domains: List[DomainCategory], limit: int = 20, offset: int = 0
    ) -> List[str]:
        """Return ticket IDs from the Redis Sorted Sets for the given domains."""

    @abstractmethod
    async def log_event(self, event_type: str, ticket: Ticket) -> None:
        """Append state transition event to Redis Stream (lightweight Kafka alternative)."""

    @abstractmethod
    async def subscribe_events(
        self, domains: List[DomainCategory]
    ) -> AsyncIterator[str]:
        """Yield JSON-encoded SSE event payloads for the consultant's domains."""