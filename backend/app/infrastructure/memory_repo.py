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
    async def atomic_accept(
        self, ticket_id: str, consultant_id: str, expected_version: int
    ) -> Optional[Ticket]:
        ticket = self._store.get(ticket_id)
        if (
            not ticket
            or ticket.status != TicketStatus.ESCALATED
            or ticket.version != expected_version
        ):
            return None
        ticket.status = TicketStatus.IN_CALL
        ticket.assigned_consultant_id = consultant_id
        ticket.version += 1
        return ticket