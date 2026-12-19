# backend/app/infrastructure/redis_queue.py
import asyncio
import json
import time
from typing import AsyncIterator, Dict, List, Set
import redis.asyncio as aioredis
from app.domain.entities import DomainCategory, Ticket
from app.domain.queue_interface import ITicketQueue


def _serialize_ticket(ticket: Ticket) -> dict:
    return {
        "id": ticket.id,
        "client_id": ticket.client_id,
        "category": ticket.category.value,
        "description": ticket.description,
        "status": ticket.status.value,
        "ai_summary": ticket.ai_summary,
        "assigned_consultant_id": ticket.assigned_consultant_id,
        "room_name": ticket.room_name,
        "version": ticket.version,
    }


class RedisTicketQueue(ITicketQueue):
    def __init__(self, redis_url: str):
        self._client = aioredis.from_url(redis_url, decode_responses=True)

    def _queue_key(self, category: DomainCategory) -> str:
        return f"queue:{category.value}"

    def _channel_key(self, category: DomainCategory) -> str:
        return f"channel:{category.value}"

    async def fanout_ticket(self, ticket: Ticket) -> None:
        score = time.time()
        await self._client.zadd(self._queue_key(ticket.category), {ticket.id: score})
        payload = json.dumps({"event": "ticket_added", "ticket": _serialize_ticket(ticket)})
        await self._client.publish(self._channel_key(ticket.category), payload)

    async def evict_ticket(self, ticket_id: str, category: DomainCategory) -> None:
        await self._client.zrem(self._queue_key(category), ticket_id)
        payload = json.dumps({"event": "ticket_removed", "ticket_id": ticket_id})
        await self._client.publish(self._channel_key(category), payload)

    async def get_cached_ticket_ids(
        self, domains: List[DomainCategory], limit: int = 20, offset: int = 0
    ) -> List[str]:
        if not domains:
            return []
        collected: List[tuple[str, float]] = []
        for d in domains:
            items = await self._client.zrange(
                self._queue_key(d), 0, offset + limit - 1, withscores=True
            )
            collected.extend(items)
        collected.sort(key=lambda x: x[1])
        return [tid for tid, _ in collected[offset : offset + limit]]

    async def log_event(self, event_type: str, ticket: Ticket) -> None:
        await self._client.xadd(
            "stream:ticket_events",
            {
                "event_type": event_type,
                "ticket_id": ticket.id,
                "category": ticket.category.value,
                "status": ticket.status.value,
                "version": str(ticket.version),
                "timestamp": str(time.time()),
            },
            maxlen=10000,
        )

    async def subscribe_events(
        self, domains: List[DomainCategory]
    ) -> AsyncIterator[str]:
        pubsub = self._client.pubsub()
        channels = [self._channel_key(d) for d in domains]
        if not channels:
            return
        await pubsub.subscribe(*channels)
        try:
            async for message in pubsub.listen():
                if message["type"] == "message":
                    yield message["data"]
        finally:
            await pubsub.unsubscribe(*channels)
            await pubsub.close()


class InMemoryTicketQueue(ITicketQueue):
    """Zero-dependency fallback for local unit tests (pytest)."""

    def __init__(self):
        self._queues: Dict[DomainCategory, List[str]] = {}
        self._subscribers: Set[tuple[frozenset, asyncio.Queue]] = set()

    async def fanout_ticket(self, ticket: Ticket) -> None:
        q = self._queues.setdefault(ticket.category, [])
        if ticket.id not in q:
            q.append(ticket.id)
        payload = json.dumps({"event": "ticket_added", "ticket": _serialize_ticket(ticket)})
        for domains, sub_q in list(self._subscribers):
            if ticket.category in domains:
                await sub_q.put(payload)

    async def evict_ticket(self, ticket_id: str, category: DomainCategory) -> None:
        q = self._queues.get(category, [])
        if ticket_id in q:
            q.remove(ticket_id)
        payload = json.dumps({"event": "ticket_removed", "ticket_id": ticket_id})
        for domains, sub_q in list(self._subscribers):
            if category in domains:
                await sub_q.put(payload)

    async def get_cached_ticket_ids(
        self, domains: List[DomainCategory], limit: int = 20, offset: int = 0
    ) -> List[str]:
        ids: List[str] = []
        for d in domains:
            ids.extend(self._queues.get(d, []))
        return ids[offset : offset + limit]

    async def log_event(self, event_type: str, ticket: Ticket) -> None:
        pass

    async def subscribe_events(
        self, domains: List[DomainCategory]
    ) -> AsyncIterator[str]:
        sub_q: asyncio.Queue = asyncio.Queue()
        entry = (frozenset(domains), sub_q)
        self._subscribers.add(entry)
        try:
            while True:
                yield await sub_q.get()
        finally:
            self._subscribers.discard(entry)