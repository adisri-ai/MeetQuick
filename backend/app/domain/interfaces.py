from abc import ABC, abstractmethod
from typing import Optional
from app.domain.entities import DomainCategory, Ticket, User

class ITicketRepository(ABC):
    @abstractmethod
    async def save(self, ticket: Ticket) -> Ticket:
        pass

    @abstractmethod
    async def get_by_id(self, ticket_id: str) -> Optional[Ticket]:
        pass

    @abstractmethod
    async def list_escalated(self) -> list[Ticket]:
        pass


class IMediaProvider(ABC):
    @abstractmethod
    async def create_room(self, room_name: str) -> None:
        pass

    @abstractmethod
    def generate_participant_token(
        self, room_name: str, participant_id: str, participant_name: str, can_publish: bool = True
    ) -> str:
        pass


class IAgentDispatcher(ABC):
    @abstractmethod
    async def dispatch_triage_agent(
        self, room_name: str, ticket_id: str, category: DomainCategory, initial_issue: str
    ) -> None:
        pass


class IMatchingStrategy(ABC):
    @abstractmethod
    def can_assign(self, ticket: Ticket, consultant_id: str, consultant_domains: list[str]) -> bool:
        pass
class IUserRepository(ABC):
    @abstractmethod
    async def create(self, user: User) -> User: ...

    @abstractmethod
    async def get_by_id(self, user_id: str) -> Optional[User]: ...

    @abstractmethod
    async def get_by_username(self, username: str) -> Optional[User]: ...

    @abstractmethod
    async def get_by_email(self, email: str) -> Optional[User]: ...

    @abstractmethod
    async def update(self, user: User) -> User: ...