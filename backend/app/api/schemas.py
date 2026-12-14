# backend/app/api/schemas.py
from pydantic import BaseModel
from typing import Optional
from app.domain.entities import DomainCategory, TicketStatus


class CreateTicketRequest(BaseModel):
    client_id: str
    category: DomainCategory
    description: str


class EscalateTicketRequest(BaseModel):
    ai_summary: str


class AcceptTicketRequest(BaseModel):
    consultant_id: str
    consultant_domains: list[str]


class TicketResponse(BaseModel):
    id: str
    client_id: str
    category: DomainCategory
    description: str
    status: TicketStatus
    ai_summary: Optional[str] = None
    assigned_consultant_id: Optional[str] = None
    room_name: Optional[str] = None


class JoinRoomResponse(BaseModel):
    livekit_url: str
    room_name: str
    token: str