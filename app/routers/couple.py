from fastapi import APIRouter
from sqlalchemy import select

from app.core.config import settings
from app.core.deps import CurrentCouple, CurrentUser, DbSession
from app.models import User
from app.schemas.auth import PartnerOut
from app.schemas.couple import CoupleOut, CoupleUpdate, InviteOut, JoinIn
from app.services import invite as invite_service

router = APIRouter(prefix="/couple", tags=["couple"])


async def _couple_out(db: DbSession, couple) -> CoupleOut:
    users = (
        await db.scalars(
            select(User).where(User.couple_id == couple.id).order_by(User.created_at)
        )
    ).all()
    return CoupleOut(
        id=couple.id,
        budget=couple.budget,
        wedding_date=couple.wedding_date,
        invite_code=couple.invite_code,
        users=[PartnerOut(id=u.id, name=u.name) for u in users],
    )


@router.get(
    "",
    response_model=CoupleOut,
    summary="Çift detayı",
    description="Çiftin bütçesini, düğün tarihini, davet kodunu ve partnerlerin listesini döner.",
)
async def get_couple(db: DbSession, couple: CurrentCouple) -> CoupleOut:
    return await _couple_out(db, couple)


@router.patch(
    "",
    response_model=CoupleOut,
    summary="Çift bilgilerini güncelle",
    description="Bütçe (0'dan büyük olmalı) ve/veya düğün tarihini günceller.",
)
async def update_couple(payload: CoupleUpdate, db: DbSession, couple: CurrentCouple) -> CoupleOut:
    data = payload.model_dump(exclude_unset=True)
    for field, value in data.items():
        setattr(couple, field, value)
    await db.commit()
    await db.refresh(couple)
    return await _couple_out(db, couple)


@router.post(
    "/invite",
    response_model=InviteOut,
    summary="Yeni davet kodu üret",
    description="Çift için yeni bir davet kodu üretir; eski kod geçersiz olur. Davet bağlantısı da döner.",
)
async def new_invite(db: DbSession, couple: CurrentCouple) -> InviteOut:
    couple.invite_code = await invite_service.generate_invite_code(db)
    await db.commit()
    return InviteOut(
        invite_code=couple.invite_code,
        invite_url=f"{settings.invite_url_base.rstrip('/')}/{couple.invite_code}",
    )


@router.post(
    "/join",
    response_model=CoupleOut,
    summary="Davet koduyla çifte katıl",
    description=(
        "Kayıtlı bir kullanıcının davet koduyla partnerinin çiftine katılmasını sağlar. "
        "Kullanıcının tek başına olduğu eski çift (ürünleriyle birlikte) silinir."
    ),
)
async def join(payload: JoinIn, db: DbSession, user: CurrentUser) -> CoupleOut:
    couple = await invite_service.join_couple(db, user, payload.invite_code)
    await db.commit()
    await db.refresh(couple)
    return await _couple_out(db, couple)
