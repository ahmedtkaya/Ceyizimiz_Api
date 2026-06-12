import uuid
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, ForeignKey, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, uuid_pk

if TYPE_CHECKING:
    from app.models.couple import Couple


class User(Base, TimestampMixin):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = uuid_pk()
    email: Mapped[str] = mapped_column(String(254), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(128))
    name: Mapped[str] = mapped_column(String(80))
    couple_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("couples.id", ondelete="SET NULL"), nullable=True
    )
    notifications_enabled: Mapped[bool] = mapped_column(Boolean, default=True)

    couple: Mapped["Couple | None"] = relationship(back_populates="users")
