# backend/tests/conftest.py\
import pytest
from httpx import ASGITransport, AsyncClient
from app.core.config import settings
settings.use_postgres = False
settings.use_redis = False
from app.domain.entities import DomainCategory
from app.domain.interfaces import IAgentDispatcher, IMediaProvider
from app.infrastructure.matching_strategies import DomainFirstMatchingStrategy
from app.infrastructure.memory_repo import InMemoryTicketRepository
from app.main import app
from app.services.ticket_service import TicketService
from app.infrastructure.user_repo import InMemoryUserRepository
from app.api.dependencies import get_ticket_queue, get_ticket_service, get_user_repository
from app.infrastructure.redis_queue import InMemoryTicketQueue

class FakeMediaAdapter(IMediaProvider):
    def __init__(self) -> None:
        self.created_rooms: list[str] = []

    async def create_room(self, room_name: str) -> None:
        self.created_rooms.append(room_name)

    def generate_participant_token(
        self, room_name: str, participant_id: str, participant_name: str, can_publish: bool = True
    ) -> str:
        return f"fake-jwt-{room_name}-{participant_id}"


class FakeAgentDispatcher(IAgentDispatcher):
    def __init__(self) -> None:
        self.dispatched: list[dict] = []

    async def dispatch_triage_agent(
        self, room_name: str, ticket_id: str, category: DomainCategory, initial_issue: str
    ) -> None:
        self.dispatched.append({"room_name": room_name, "ticket_id": ticket_id})


@pytest.fixture
def fake_dispatcher() -> FakeAgentDispatcher:
    return FakeAgentDispatcher()


@pytest.fixture
def test_service(fake_dispatcher: FakeAgentDispatcher) -> TicketService:
    return TicketService(
        repo=InMemoryTicketRepository(),
        media_provider=FakeMediaAdapter(),
        matching_strategy=DomainFirstMatchingStrategy(),
        agent_dispatcher=fake_dispatcher,
    )


@pytest.fixture
async def async_client(test_service: TicketService):
    app.dependency_overrides[get_ticket_service] = lambda: test_service
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        yield client
    app.dependency_overrides.clear()
@pytest.fixture(autouse=True)
def reset_user_repo():
    fresh_repo = InMemoryUserRepository()
    app.dependency_overrides[get_user_repository] = lambda: fresh_repo
    yield fresh_repo
    app.dependency_overrides.pop(get_user_repository, None)
@pytest.fixture
def test_service(fake_dispatcher: FakeAgentDispatcher) -> TicketService:
    return TicketService(
        repo=InMemoryTicketRepository(),
        media_provider=FakeMediaAdapter(),
        matching_strategy=DomainFirstMatchingStrategy(),
        agent_dispatcher=fake_dispatcher
    )