from fastapi import APIRouter

from app.core.deps import CurrentUser, DbSession
from app.schemas.user import UserOut, UserUpdate

router = APIRouter(prefix="/users", tags=["users"])


@router.patch(
    "/me",
    response_model=UserOut,
    summary="Profili güncelle",
    description="Kullanıcının adını ve/veya bildirim tercihini günceller.",
)
async def update_me(payload: UserUpdate, db: DbSession, user: CurrentUser) -> UserOut:
    data = payload.model_dump(exclude_unset=True)
    for field, value in data.items():
        setattr(user, field, value)
    await db.commit()
    await db.refresh(user)
    return UserOut.model_validate(user)
