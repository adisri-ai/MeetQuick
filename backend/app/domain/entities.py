from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Optional
import uuid
from pydantic import BaseModel, Field


class TicketStatus(str, Enum):
    OPEN = "OPEN"
    AI_TRIAGE = "AI_TRIAGE"
    ESCALATED = "ESCALATED"
    IN_CALL = "IN_CALL"
    RESOLVED = "RESOLVED"


class DomainCategory(str, Enum):
    CAREER = "CAREER"
    FINANCE = "FINANCE"
    PERSONAL = "PERSONAL"


@dataclass
class Ticket:
    client_id: str
    category: DomainCategory
    description: str
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    status: TicketStatus = TicketStatus.OPEN
    ai_summary: Optional[str] = None
    assigned_consultant_id: Optional[str] = None
    room_name: Optional[str] = None
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

class UserRole(str, Enum):
    USER = "USER"
    CONSULTANT = "CONSULTANT"

class User(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    username: str  # Stored lowercase, unique index
    email: str     # Stored lowercase, unique index (private)
    full_name: str
    hashed_password: str
    role: UserRole
    bio: str = ""
    # Consultant-specific settings (which ticket categories they accept)
    qualified_domains: list[DomainCategory] = Field(default_factory=list)