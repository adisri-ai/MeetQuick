# backend/app/domain/entities.py (add/update Ticket dataclass)
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import List, Optional


class UserRole(str, Enum):
    USER = "USER"
    CONSULTANT = "CONSULTANT"


class DomainCategory(str, Enum):
    CAREER = "CAREER"
    FINANCE = "FINANCE"
    PERSONAL = "PERSONAL"


class TicketStatus(str, Enum):
    AI_TRIAGE = "AI_TRIAGE"
    ESCALATED = "ESCALATED"
    IN_CALL = "IN_CALL"
    RESOLVED = "RESOLVED"


@dataclass
class User:
    id: str
    username: str
    email: str
    full_name: str
    hashed_password: str
    role: UserRole
    qualified_domains: List[DomainCategory] = field(default_factory=list)
    bio: str = ""
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


@dataclass
class Ticket:
    id: str
    client_id: str
    category: DomainCategory
    description: str
    status: TicketStatus = TicketStatus.AI_TRIAGE
    ai_summary: Optional[str] = None
    assigned_consultant_id: Optional[str] = None
    room_name: Optional[str] = None
    version: int = 1
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))