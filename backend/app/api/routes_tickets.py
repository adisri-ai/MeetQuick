# backend/app/api/routes_tickets.py
from fastapi import APIRouter, Depends, HTTPException
from app.api.dependencies import (
    get_current_user,
    get_ticket_service,
    require_role,
)
from app.api.schemas import (
    CreateTicketRequest,
    EscalateTicketRequest,
    JoinRoomResponse,
    TicketResponse,
)
from app.core.config import settings
from app.domain.entities import User, UserRole
from app.domain.state_machine import InvalidStateTransitionError
from app.services.ticket_service import (
    ConsultantMatchError,
    TicketNotFoundError,
    TicketService,
)
import json
from fastapi.responses import StreamingResponse
from app.api.dependencies import get_ticket_queue
from app.domain.queue_interface import ITicketQueue
router = APIRouter(prefix="/api/tickets", tags=["Tickets"])


@router.post("/", response_model=TicketResponse, status_code=201)
async def create_ticket(
    payload: CreateTicketRequest,
    current_user: User = Depends(require_role(UserRole.USER)),
    service: TicketService = Depends(get_ticket_service),
):
    try:
        ticket = await service.create_and_start_triage(
            client_id=current_user.username,
            category=payload.category,
            description=payload.description,
        )
        return TicketResponse(**ticket.__dict__)
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail=f"LiveKit media server unreachable on {settings.livekit_url}: {exc}",
        )


@router.post("/{ticket_id}/escalate", response_model=TicketResponse)
async def escalate_ticket(
    ticket_id: str,
    payload: EscalateTicketRequest,
    service: TicketService = Depends(get_ticket_service),
):
    try:
        ticket = await service.complete_ai_triage_and_escalate(ticket_id, payload.ai_summary)
        return TicketResponse(**ticket.__dict__)
    except TicketNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except InvalidStateTransitionError as exc:
        raise HTTPException(status_code=409, detail=str(exc))


@router.post("/{ticket_id}/accept", response_model=TicketResponse)
async def accept_ticket(
    ticket_id: str,
    current_user: User = Depends(require_role(UserRole.CONSULTANT)),
    service: TicketService = Depends(get_ticket_service),
):
    try:
        ticket = await service.accept_escalation(
            ticket_id=ticket_id,
            consultant_id=current_user.username,
            consultant_domains=[d.value for d in current_user.qualified_domains],
        )
        return TicketResponse(**ticket.__dict__)
    except TicketNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except ConsultantMatchError as exc:
        raise HTTPException(status_code=403, detail=str(exc))
    except InvalidStateTransitionError as exc:
        raise HTTPException(status_code=409, detail=str(exc))


@router.get("/{ticket_id}/join", response_model=JoinRoomResponse)
async def join_consultation_room(
    ticket_id: str,
    current_user: User = Depends(get_current_user),
    service: TicketService = Depends(get_ticket_service),
):
    ticket = await service._get_or_raise(ticket_id)
    # Prevent unauthorized users from joining someone else's private room
    if current_user.role == UserRole.USER and ticket.client_id != current_user.username:
        raise HTTPException(status_code=403, detail="Not authorized to join this session")
    if (
        current_user.role == UserRole.CONSULTANT
        and ticket.assigned_consultant_id not in (None, current_user.username)
    ):
        raise HTTPException(status_code=403, detail="Ticket assigned to another consultant")

    try:
        token = service.get_join_token(
            ticket,
            user_id=current_user.username,
            display_name=current_user.full_name,
        )
        return JoinRoomResponse(
            livekit_url=settings.livekit_url,
            room_name=ticket.room_name,
            token=token,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/escalated", response_model=list[TicketResponse])
async def list_escalated_tickets(
    current_user: User = Depends(require_role(UserRole.CONSULTANT)),
    service: TicketService = Depends(get_ticket_service),
):
    tickets = await service.list_escalated_tickets()
    allowed = set(current_user.qualified_domains)
    filtered = [t for t in tickets if t.category in allowed]
    return [TicketResponse(**t.__dict__) for t in filtered]


@router.post("/{ticket_id}/resolve", response_model=TicketResponse)
async def resolve_ticket(
    ticket_id: str,
    current_user: User = Depends(get_current_user),
    service: TicketService = Depends(get_ticket_service),
):
    try:
        ticket = await service.resolve_ticket(ticket_id)
        return TicketResponse(**ticket.__dict__)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.get("/stream")
async def stream_escalated_tickets(
    current_user: User = Depends(require_role(UserRole.CONSULTANT)),
    queue: ITicketQueue = Depends(get_ticket_queue),
):
    """SSE endpoint pushing real-time ticket_added and ticket_removed events."""
    async def event_generator():
        yield ": connected\n\n"
        async for data in queue.subscribe_events(current_user.qualified_domains):
            yield f"data: {data}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "Connection": "keep-alive"},
    )