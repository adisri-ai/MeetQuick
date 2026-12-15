from typing import Optional
from motor.motor_asyncio import AsyncIOMotorDatabase
from pymongo.errors import DuplicateKeyError
from app.domain.entities import User
from app.domain.interfaces import IUserRepository


class InMemoryUserRepository(IUserRepository):
    def __init__(self):
        self._by_id: dict[str, User] = {}

    async def create(self, user: User) -> User:
        uname = user.username.lower()
        email = user.email.lower()
        for existing in self._by_id.values():
            if existing.username.lower() == uname:
                raise ValueError("Username is already taken")
            if existing.email.lower() == email:
                raise ValueError("Email is already registered")
        user.username = uname
        user.email = email
        self._by_id[user.id] = user
        return user

    async def get_by_id(self, user_id: str) -> Optional[User]:
        return self._by_id.get(user_id)

    async def get_by_username(self, username: str) -> Optional[User]:
        target = username.lower()
        return next((u for u in self._by_id.values() if u.username == target), None)

    async def get_by_email(self, email: str) -> Optional[User]:
        target = email.lower()
        return next((u for u in self._by_id.values() if u.email == target), None)

    async def update(self, user: User) -> User:
        self._by_id[user.id] = user
        return user


class MongoUserRepository(IUserRepository):
    def __init__(self, db: AsyncIOMotorDatabase):
        self._col = db["users"]

    async def ensure_indexes(self) -> None:
        await self._col.create_index("username", unique=True)
        await self._col.create_index("email", unique=True)

    async def create(self, user: User) -> User:
        user.username = user.username.lower().strip()
        user.email = user.email.lower().strip()
        doc = user.model_dump()
        doc["_id"] = doc.pop("id")
        try:
            await self._col.insert_one(doc)
        except DuplicateKeyError as exc:
            msg = str(exc)
            if "username" in msg:
                raise ValueError("Username is already taken")
            raise ValueError("Email is already registered")
        return user

    def _to_entity(self, doc: Optional[dict]) -> Optional[User]:
        if not doc:
            return None
        doc["id"] = str(doc.pop("_id"))
        return User(**doc)

    async def get_by_id(self, user_id: str) -> Optional[User]:
        return self._to_entity(await self._col.find_one({"_id": user_id}))

    async def get_by_username(self, username: str) -> Optional[User]:
        return self._to_entity(await self._col.find_one({"username": username.lower().strip()}))

    async def get_by_email(self, email: str) -> Optional[User]:
        return self._to_entity(await self._col.find_one({"email": email.lower().strip()}))

    async def update(self, user: User) -> User:
        doc = user.model_dump()
        uid = doc.pop("id")
        await self._col.update_one({"_id": uid}, {"$set": doc})
        return user