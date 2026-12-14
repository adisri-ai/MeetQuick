from app.domain.entities import Ticket, TicketStatus


class InvalidStateTransitionError(Exception):
    pass


class TicketStateMachine:
    _ALLOWED_TRANSITIONS: dict[TicketStatus, set[TicketStatus]] = {
        TicketStatus.OPEN: {TicketStatus.AI_TRIAGE},
        TicketStatus.AI_TRIAGE: {TicketStatus.ESCALATED, TicketStatus.RESOLVED},
        TicketStatus.ESCALATED: {TicketStatus.IN_CALL},
        TicketStatus.IN_CALL: {TicketStatus.RESOLVED},
        TicketStatus.RESOLVED: set(),
    }

    @classmethod
    def transition(cls, ticket: Ticket, target_status: TicketStatus) -> None:
        allowed = cls._ALLOWED_TRANSITIONS.get(ticket.status, set())
        if target_status not in allowed:
            raise InvalidStateTransitionError(
                f"Cannot transition ticket {ticket.id} from {ticket.status} to {target_status}"
            )
        ticket.status = target_status