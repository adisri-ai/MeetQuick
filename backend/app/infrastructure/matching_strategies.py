# backend/app/infrastructure/matching_strategies.py
from app.domain.entities import Ticket
from app.domain.interfaces import IMatchingStrategy


class DomainFirstMatchingStrategy(IMatchingStrategy):
    """Phase 1 Strategy: Ensures consultant handles the ticket's domain category."""

    def can_assign(self, ticket: Ticket, consultant_id: str, consultant_domains: list[str]) -> bool:
        return ticket.category.value in consultant_domains