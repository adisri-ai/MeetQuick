# backend/app/infrastructure/postgres_repos.py
from typing import List, Optional
from sqlalchemy import select, update
from app.domain.entities import DomainCategory, Ticket, TicketStatus, User, UserRole
from app.infrastructure.postgres_db import PostgresDatabase, TicketModel, UserModel


def _to_user(m: UserModel) -> User:
    return User(
        id=m.id,
        username=m.username,
        email=m.email,
        full_name=m.full_name,
        hashed_password=m.hashed_password,
        role=UserRole(m.role),
        qualified_domains=[DomainCategory(d) for d in (m.qualified_domains or [])],
        bio=m.bio or "",
        created_at=m.created_at,
    )


def _to_ticket(m: TicketModel) -> Ticket:
    return Ticket(
        id=m.id,
        client_id=m.client_id,
        category=DomainCategory(m.category),
        description=m.description,
        status=TicketStatus(m.status),
        ai_summary=m.ai_summary,
        assigned_consultant_id=m.assigned_consultant_id,
        room_name=m.room_name,
        version=m.version,
        created_at=m.created_at,
    )


class PostgresUserRepository:
    def __init__(self, db: PostgresDatabase):
        self._db = db

    async def save(self, user: User) -> User:
        async with self._db.session_factory() as session:
            existing = await session.get(UserModel, user.id)
            if existing:
                existing.full_name = user.full_name
                existing.bio = user.bio
                existing.qualified_domains = [d.value for d in user.qualified_domains]
            else:
                session.add(
                    UserModel(
                        id=user.id,
                        username=user.username,
                        email=user.email,
                        full_name=user.full_name,
                        hashed_password=user.hashed_password,
                        role=user.role.value,
                        qualified_domains=[d.value for d in user.qualified_domains],
                        bio=user.bio,
                        created_at=user.created_at,
                    )
                )
            await session.commit()
        return user

    async def get_by_id(self, user_id: str) -> Optional[User]:
        async with self._db.session_factory() as session:
            model = await session.get(UserModel, user_id)
            return _to_user(model) if model else None

    async def get_by_username(self, username: str) -> Optional[User]:
        async with self._db.session_factory() as session:
            res = await session.execute(
                select(UserModel).where(UserModel.username == username.lower())
            )
            model = res.scalar_one_or_none()
            return _to_user(model) if model else None

    async def get_by_email(self, email: str) -> Optional[User]:
        async with self._db.session_factory() as session:
            res = await session.execute(
                select(UserModel).where(UserModel.email == email.lower())
            )
            model = res.scalar_one_or_none()
            return _to_user(model) if model else None


class PostgresTicketRepository:
    def __init__(self, db: PostgresDatabase):
        self._db = db

    async def save(self, ticket: Ticket) -> Ticket:
        async with self._db.session_factory() as session:
            existing = await session.get(TicketModel, ticket.id)
            if existing:
                existing.status = ticket.status.value
                existing.ai_summary = ticket.ai_summary
                existing.assigned_consultant_id = ticket.assigned_consultant_id
                existing.room_name = ticket.room_name
                existing.version = ticket.version
            else:
                session.add(
                    TicketModel(
                        id=ticket.id,
                        client_id=ticket.client_id,
                        category=ticket.category.value,
                        description=ticket.description,
                        status=ticket.status.value,
                        ai_summary=ticket.ai_summary,
                        assigned_consultant_id=ticket.assigned_consultant_id,
                        room_name=ticket.room_name,
                        version=ticket.version,
                        created_at=ticket.created_at,
                    )
                )
            await session.commit()
        return ticket

    async def get_by_id(self, ticket_id: str) -> Optional[Ticket]:
        async with self._db.session_factory() as session:
            model = await session.get(TicketModel, ticket_id)
            return _to_ticket(model) if model else None

    async def get_many_by_ids(self, ticket_ids: List[str]) -> List[Ticket]:
        if not ticket_ids:
            return []
        async with self._db.session_factory() as session:
            res = await session.execute(
                select(TicketModel).where(
                    TicketModel.id.in_(ticket_ids),
                    TicketModel.status == TicketStatus.ESCALATED.value,
                )
            )
            return [_to_ticket(m) for m in res.scalars().all()]

    async def list_by_status(self, status: TicketStatus) -> List[Ticket]:
        async with self._db.session_factory() as session:
            res = await session.execute(
                select(TicketModel)
                .where(TicketModel.status == status.value)
                .order_by(TicketModel.created_at.desc())
            )
            return [_to_ticket(m) for m in res.scalars().all()]

    async def list_escalated_by_domains(
        self, domains: List[DomainCategory], limit: int = 20, offset: int = 0
    ) -> List[Ticket]:
        if not domains:
            return []
        async with self._db.session_factory() as session:
            res = await session.execute(
                select(TicketModel)
                .where(
                    TicketModel.status == TicketStatus.ESCALATED.value,
                    TicketModel.category.in_([d.value for d in domains]),
                )
                .order_by(TicketModel.created_at.asc())
                .limit(limit)
                .offset(offset)
            )
            return [_to_ticket(m) for m in res.scalars().all()]

    async def atomic_accept(
        self, ticket_id: str, consultant_id: str, expected_version: int
    ) -> Optional[Ticket]:
        """
        Optimistic locking + atomic single-writer transition in one SQL statement.
        Returns updated Ticket if this consultant won the race, else None.
        """
        async with self._db.session_factory() as session:
            stmt = (
                update(TicketModel)
                .where(
                    TicketModel.id == ticket_id,
                    TicketModel.status == TicketStatus.ESCALATED.value,
                    TicketModel.version == expected_version,
                )
                .values(
                    status=TicketStatus.IN_CALL.value,
                    assigned_consultant_id=consultant_id,
                    version=expected_version + 1,
                )
                .returning(TicketModel)
            )
            res = await session.execute(stmt)
            row = res.scalar_one_or_none()
            await session.commit()
            return _to_ticket(row) if row else None