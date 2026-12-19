# backend/tests/test_queue_and_locking.py
import asyncio
import json
import pytest
from app.domain.entities import DomainCategory, Ticket, TicketStatus
from app.infrastructure.redis_queue import InMemoryTicketQueue
from app.infrastructure.memory_repo import InMemoryTicketRepository

def _make_ticket(ticket_id: str, category: DomainCategory = DomainCategory.CAREER) -> Ticket:
    return Ticket(
        id=ticket_id,
        client_id="alice",
        category=category,
        description="Need resume review",
        status=TicketStatus.ESCALATED,
        ai_summary="Strong backend projects, wants FAANG prep.",
        version=1,
    )


@pytest.mark.asyncio
async def test_fanout_and_eviction_update_domain_queue():
    """Verify fanout-on-write adds to the right domain and eviction removes it."""
    queue = InMemoryTicketQueue()
    career_ticket = _make_ticket("t-1", DomainCategory.CAREER)
    finance_ticket = _make_ticket("t-2", DomainCategory.FINANCE)

    await queue.fanout_ticket(career_ticket)
    await queue.fanout_ticket(finance_ticket)

    assert await queue.get_cached_ticket_ids([DomainCategory.CAREER]) == ["t-1"]
    assert await queue.get_cached_ticket_ids([DomainCategory.FINANCE]) == ["t-2"]

    await queue.evict_ticket("t-1", DomainCategory.CAREER)
    assert await queue.get_cached_ticket_ids([DomainCategory.CAREER]) == []
    assert await queue.get_cached_ticket_ids([DomainCategory.FINANCE]) == ["t-2"]


@pytest.mark.asyncio
async def test_sse_subscriber_receives_only_qualified_domain_events():
    """Verify consultants only receive ticket_added/ticket_removed for their domains."""
    queue = InMemoryTicketQueue()
    received = []

    async def listener():
        async for raw_event in queue.subscribe_events([DomainCategory.CAREER]):
            received.append(json.loads(raw_event))
            if len(received) == 2:
                break

    task = asyncio.create_task(listener())
    await asyncio.sleep(0.05)  # allow subscription to register

    # Unrelated domain should be ignored
    await queue.fanout_ticket(_make_ticket("t-fin", DomainCategory.FINANCE))
    # Qualified domain add + remove should arrive
    await queue.fanout_ticket(_make_ticket("t-car", DomainCategory.CAREER))
    await queue.evict_ticket("t-car", DomainCategory.CAREER)

    await asyncio.wait_for(task, timeout=2.0)

    assert len(received) == 2
    assert received[0]["event"] == "ticket_added"
    assert received[0]["ticket"]["id"] == "t-car"
    assert received[1]["event"] == "ticket_removed"
    assert received[1]["ticket_id"] == "t-car"


@pytest.mark.asyncio
async def test_concurrent_ticket_acceptance_only_one_winner():
    """
    Simulate two consultants clicking 'Accept' at the exact same millisecond.
    Only one must succeed; the second must get None (409 Conflict at API layer).
    """
    ticket_repo = InMemoryTicketRepository()
    ticket = _make_ticket("t-race", DomainCategory.CAREER)
    await ticket_repo.save(ticket)

    res1, res2 = await asyncio.gather(
        ticket_repo.atomic_accept("t-race", consultant_id="consult_a", expected_version=1),
        ticket_repo.atomic_accept("t-race", consultant_id="consult_b", expected_version=1),
    )

    winners = [r for r in (res1, res2) if r is not None]
    assert len(winners) == 1
    assert winners[0].status == TicketStatus.IN_CALL
    assert winners[0].version == 2


@pytest.mark.asyncio
async def test_accept_fails_on_stale_version():
    """Optimistic lock must reject an update if version has already incremented."""
    ticket_repo = InMemoryTicketRepository()
    ticket = _make_ticket("t-stale", DomainCategory.CAREER)
    await ticket_repo.save(ticket)

    # Wrong version
    result = await ticket_repo.atomic_accept("t-stale", consultant_id="consult_a", expected_version=99)
    assert result is None