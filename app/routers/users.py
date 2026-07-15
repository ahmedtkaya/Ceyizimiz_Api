from fastapi import APIRouter, HTTPException, Response, status

from app.core.deps import CurrentUser, DbSession
from app.schemas.user import (
    DELETE_CONFIRMATION_TEXT,
    AccountDeleteIn,
    UserOut,
    UserUpdate,
)
from app.services import account as account_service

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


@router.delete(
    "/me",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Hesabı sil",
    description=(
        f"Hesabı kalıcı olarak siler. Onay için gövdedeki `confirmation` alanına "
        f"`{DELETE_CONFIRMATION_TEXT}` yazılmalıdır; aksi halde 400 döner.\n\n"
        "Partneri olan kullanıcılarda ortak liste korunur ve kullanıcının eklediği "
        "ürünler partnere devredilir. Kullanıcı tek başınaysa çift ve ürünleri de silinir.\n\n"
        "Silme sonrası kullanıcının access ve refresh token'ları geçersizleşir (401 "
        "döner), yani istemci otomatik olarak çıkış yapmış olur."
    ),
    responses={400: {"description": "Onay metni hatalı"}},
)
async def delete_me(payload: AccountDeleteIn, db: DbSession, user: CurrentUser) -> Response:
    if payload.confirmation.strip().lower() != DELETE_CONFIRMATION_TEXT:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Onay metni hatalı. Silmek için '{DELETE_CONFIRMATION_TEXT}' yazın.",
        )
    await account_service.delete_account(db, user)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
