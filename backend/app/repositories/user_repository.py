from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User


class UserRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, user_id: int) -> User | None:
        return await self._session.scalar(select(User).where(User.id == user_id))

    async def get_by_email(self, email: str) -> User | None:
        """`email` çağıran tarafından küçük harfe çevrilmiş olmalıdır."""
        return await self._session.scalar(select(User).where(User.email == email))

    async def add(self, user: User) -> User:
        self._session.add(user)
        await self._session.flush()
        # Sunucu tarafı varsayılanlar (created_at) yanıta girebilmesi için yeniden okunur.
        await self._session.refresh(user)
        return user
