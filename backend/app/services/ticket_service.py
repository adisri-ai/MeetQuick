import uuid
from app.domain.entities import DomainCategory, Ticket, TicketStatus
from app.domain.interfaces import (
    IAgentDispatcher,
    IMatchingStrategy,
    IMediaProvider,
    ITicketRepository,
)
from app.domain.state_machine import TicketStateMachine


class TicketNotFoundError(Exception):
    pass


class ConsultantMatchError(Exception):
    pass


class TicketService:
    def __init__(
        self,
        repo: ITicketRepository,
        media_provider: IMediaProvider,
        matching_strategy: IMatchingStrategy,
        agent_dispatcher: IAgentDispatcher,
    ) -> None:
        self._repo = repo
        self._media = media_provider
        self._matcher = matching_strategy
        self._dispatcher = agent_dispatcher

    async def create_and_start_triage(
        self, client_id: str, category: DomainCategory, description: str
    ) -> Ticket:
        ticket = Ticket(
            id=str(uuid.uuid4()),
            client_id=client_id,
            category=category,
            description=description,
        )
        room_name = f"consult-room-{ticket.id}"

        await self._media.create_room(room_name)
        ticket.room_name = room_name
        TicketStateMachine.transition(ticket, TicketStatus.AI_TRIAGE)
        await self._repo.save(ticket)

        await self._dispatcher.dispatch_triage_agent(
            room_name=room_name,
            ticket_id=ticket.id,
            category=category,
            initial_issue=description,
        )
        return ticket

    async def complete_ai_triage_and_escalate(self, ticket_id: str, ai_summary: str) -> Ticket:
        ticket = await self._get_or_raise(ticket_id)
        ticket.ai_summary = ai_summary
        TicketStateMachine.transition(ticket, TicketStatus.ESCALATED)
        return await self._repo.save(ticket)

    async def accept_escalation(
        self, ticket_id: str, consultant_id: str, consultant_domains: list[str]
    ) -> Ticket:
        ticket = await self._get_or_raise(ticket_id)
        if not self._matcher.can_assign(ticket, consultant_id, consultant_domains):
            raise ConsultantMatchError(f"Consultant {consultant_id} is not qualified for {ticket.category}")

        ticket.assigned_consultant_id = consultant_id
        TicketStateMachine.transition(ticket, TicketStatus.IN_CALL)
        return await self._repo.save(ticket)

    def get_join_token(self, ticket: Ticket, user_id: str, display_name: str) -> str:
        active_statuses = {TicketStatus.AI_TRIAGE, TicketStatus.ESCALATED, TicketStatus.IN_CALL}
        if not ticket.room_name or ticket.status not in active_statuses:
            raise ValueError("Consultation room is not active.")
        return self._media.generate_participant_token(
            room_name=ticket.room_name,
            participant_id=user_id,
            participant_name=display_name,
        )

    async def list_escalated_tickets(self) -> list[Ticket]:
        return await self._repo.list_escalated()

    async def _get_or_raise(self, ticket_id: str) -> Ticket:
        ticket = await self._repo.get_by_id(ticket_id)
        if not ticket:
            raise TicketNotFoundError(f"Ticket {ticket_id} not found")
        return ticket
    async def resolve_ticket(self, ticket_id: str) -> Ticket:
        ticket = await self._repo.get_by_id(ticket_id)
        if not ticket:
            raise ValueError(f"Ticket {ticket_id} not found")

        if ticket.status != TicketStatus.RESOLVED:
            TicketStateMachine.transition(ticket, TicketStatus.RESOLVED)
            await self._repo.save(ticket)
        return ticket