import uuid
from datetime import date
from typing import TYPE_CHECKING

from sqlalchemy import Date, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, uuid_pk

if TYPE_CHECKING:
    from app.models.product import Product
    from app.models.user import User


class Couple(Base, TimestampMixin):
    __tablename__ = "couples"

    id: Mapped[uuid.UUID] = uuid_pk()
    budget: Mapped[int] = mapped_column(Integer, default=250000)
    wedding_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    invite_code: Mapped[str] = mapped_column(String(16), unique=True, index=True)

    users: Mapped[list["User"]] = relationship(back_populates="couple")
    products: Mapped[list["Product"]] = relationship(
        back_populates="couple", cascade="all, delete-orphan"
    )
