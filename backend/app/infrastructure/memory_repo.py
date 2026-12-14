# backend/app/infrastructure/memory_repo.py
from typing import Optional
from app.domain.entities import Ticket, TicketStatus
from app.domain.interfaces import ITicketRepository


class InMemoryTicketRepository(ITicketRepository):
    def __init__(self) -> None:
        self._store: dict[str, Ticket] = {}

    async def save(self, ticket: Ticket) -> Ticket:
        self._store[ticket.id] = ticket
        return ticket

    async def get_by_id(self, ticket_id: str) -> Optional[Ticket]:
        return self._store.get(ticket_id)

    async def list_escalated(self) -> list[Ticket]:
        return [t for t in self._store.values() if t.status == TicketStatus.ESCALATED]