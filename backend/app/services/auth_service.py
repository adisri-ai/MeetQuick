import re
from app.core.security import create_access_token, hash_password, verify_password
from app.domain.entities import DomainCategory, User, UserRole
from app.domain.interfaces import IUserRepository
import uuid 

USERNAME_REGEX = re.compile(r"^[a-z0-9_]{3,24}$")


class AuthService:
    def __init__(self, user_repo: IUserRepository):
        self._repo = user_repo

    async def is_username_available(self, username: str) -> bool:
        normalized = username.lower().strip()
        if not USERNAME_REGEX.match(normalized):
            return False
        existing = await self._repo.get_by_username(normalized)
        return existing is None

    async def register(
        self,
        username: str,
        email: str,
        full_name: str,
        password: str,
        role: UserRole,
        qualified_domains: list[DomainCategory] | None = None,
    ) -> tuple[User, str]:
        normalized_username = username.lower().strip()
        if not USERNAME_REGEX.match(normalized_username):
            raise ValueError(
                "Username must be 3–24 characters using lowercase letters, numbers, or underscores."
            )
        if len(password) < 6:
            raise ValueError("Password must be at least 6 characters.")

        domains = (
            qualified_domains
            if (role == UserRole.CONSULTANT and qualified_domains)
            else ([DomainCategory.CAREER] if role == UserRole.CONSULTANT else [])
        )

        user = User(
            id=str(uuid.uuid4()),
            username=normalized_username,
            email=email.lower().strip(),
            full_name=full_name.strip(),
            hashed_password=hash_password(password),
            role=role,
            qualified_domains=domains,
        )
        saved = await self._repo.create(user)
        token = create_access_token(saved.id, saved.username, saved.role)
        return saved, token

    async def login(self, identifier: str, password: str) -> tuple[User, str]:
        lookup = identifier.lower().strip()
        user = (
            await self._repo.get_by_email(lookup)
            if "@" in lookup
            else await self._repo.get_by_username(lookup)
        )
        if not user or not verify_password(password, user.hashed_password):
            raise ValueError("Invalid credentials.")
        token = create_access_token(user.id, user.username, user.role)
        return user, token

    async def update_settings(
        self,
        user: User,
        full_name: str | None = None,
        bio: str | None = None,
        qualified_domains: list[DomainCategory] | None = None,
    ) -> User:
        if full_name is not None:
            user.full_name = full_name.strip()
        if bio is not None:
            user.bio = bio.strip()
        if qualified_domains is not None:
            if user.role != UserRole.CONSULTANT:
                raise ValueError("Only consultants can configure advisory ticket domains.")
            if len(qualified_domains) == 0:
                raise ValueError("Consultants must select at least one advisory domain.")
            user.qualified_domains = qualified_domains
        return await self._repo.update(user)