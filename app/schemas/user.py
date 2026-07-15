from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    email: str
    name: str
    couple_id: UUID | None
    notifications_enabled: bool


class UserUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=80)
    notifications_enabled: bool | None = None


# Kullanicinin hesabi silmek icin modaldeki inputa yazmasi gereken metin
DELETE_CONFIRMATION_TEXT = "delete"


class AccountDeleteIn(BaseModel):
    confirmation: str = Field(
        description=f"Silme islemini onaylamak icin '{DELETE_CONFIRMATION_TEXT}' yazilmali",
        examples=[DELETE_CONFIRMATION_TEXT],
    )
