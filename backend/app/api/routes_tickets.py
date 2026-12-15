# backend/app/api/routes_tickets.py
from fastapi import APIRouter, Depends, HTTPException
from app.api.dependencies import get_ticket_service
from app.api.schemas import (
    AcceptTicketRequest,
    CreateTicketRequest,
    EscalateTicketRequest,
    JoinRoomResponse,
    TicketResponse,
)
from app.core.config import settings
from app.domain.state_machine import InvalidStateTransitionError
from app.services.ticket_service import (
    ConsultantMatchError,
    TicketNotFoundError,
    TicketService,
)

router = APIRouter(prefix="/api/tickets", tags=["Tickets"])


@router.post("/", response_model=TicketResponse, status_code=201)
async def create_ticket(
    payload: CreateTicketRequest,
    service: TicketService = Depends(get_ticket_service),
):
    ticket = await service.create_and_start_triage(
        client_id=payload.client_id,
        category=payload.category,
        description=payload.description,
    )
    return TicketResponse(**ticket.__dict__)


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
    payload: AcceptTicketRequest,
    service: TicketService = Depends(get_ticket_service),
):
    try:
        ticket = await service.accept_escalation(
            ticket_id=ticket_id,
            consultant_id=payload.consultant_id,
            consultant_domains=payload.consultant_domains,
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
    user_id: str,
    display_name: str,
    service: TicketService = Depends(get_ticket_service),
):
    ticket = await service._get_or_raise(ticket_id)
    try:
        token = service.get_join_token(ticket, user_id=user_id, display_name=display_name)
        return JoinRoomResponse(
            livekit_url=settings.livekit_url,
            room_name=ticket.room_name,
            token=token,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
@router.get("/escalated", response_model=list[TicketResponse])
async def list_escalated_tickets(
    service: TicketService = Depends(get_ticket_service),
):
    tickets = await service.list_escalated_tickets()
    return [TicketResponse(**t.__dict__) for t in tickets]
@router.post("/{ticket_id}/resolve", response_model=TicketResponse)
async def resolve_ticket(
    ticket_id: str,
    service: TicketService = Depends(get_ticket_service),
):
    try:
        return await service.resolve_ticket(ticket_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))