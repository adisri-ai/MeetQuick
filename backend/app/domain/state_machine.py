# backend/app/domain/state_machine.py
from app.domain.entities import TicketStatus, Ticket


class InvalidStateTransitionError(Exception):
    pass


class TicketStateMachine:
    ALLOWED_TRANSITIONS = {
        TicketStatus.AI_TRIAGE: {TicketStatus.ESCALATED, TicketStatus.RESOLVED},
        TicketStatus.ESCALATED: {TicketStatus.IN_CALL, TicketStatus.RESOLVED},
        TicketStatus.IN_CALL: {TicketStatus.RESOLVED},
        TicketStatus.RESOLVED: set(),
    }

    @classmethod
    def validate_transition(cls, current: TicketStatus, target: TicketStatus) -> None:
        if target not in cls.ALLOWED_TRANSITIONS.get(current, set()):
            raise InvalidStateTransitionError(
                f"Cannot transition ticket from {current.value} to {target.value}"
            )
    @classmethod
    def transition(cls, ticket: Ticket, target: TicketStatus) -> Ticket:
        if ticket.status == target:
            return ticket
        cls.validate_transition(ticket.status, target)
        ticket.status = target
        return ticket