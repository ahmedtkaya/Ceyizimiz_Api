import jwt
from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select

from app.core.deps import CurrentUser, DbSession
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.models import Couple, User
from app.schemas.auth import (
    AccessTokenOut,
    AuthOut,
    CoupleSummary,
    LoginIn,
    MeOut,
    PartnerOut,
    RefreshIn,
    RegisterIn,
)
from app.schemas.user import UserOut
from app.services import invite as invite_service

router = APIRouter(prefix="/auth", tags=["auth"])


def _auth_out(user: User) -> AuthOut:
    return AuthOut(
        access_token=create_access_token(user.id),
        refresh_token=create_refresh_token(user.id),
        user=UserOut.model_validate(user),
    )


@router.post(
    "/register",
    response_model=AuthOut,
    status_code=status.HTTP_201_CREATED,
    summary="Kayıt ol",
    description=(
        "Yeni kullanıcı kaydı oluşturur. `invite_code` verilirse kullanıcı o çifte "
        "katılır (çift doluysa veya kod geçersizse 409); verilmezse yeni bir çift "
        "oluşturulur. Kullanıcı bilgisi ve token çifti döner."
    ),
)
async def register(payload: RegisterIn, db: DbSession) -> AuthOut:
    email = payload.email.lower()
    existing = await db.scalar(select(User.id).where(User.email == email))
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="Bu e-posta zaten kayıtlı"
        )

    if payload.invite_code:
        couple = await invite_service.get_couple_by_invite_code(db, payload.invite_code)
        if await invite_service.member_count(db, couple.id) >= invite_service.MAX_COUPLE_SIZE:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Bu çift zaten iki kişiden oluşuyor",
            )
    else:
        couple = await invite_service.create_couple(db)

    user = User(
        email=email,
        password_hash=hash_password(payload.password),
        name=payload.name,
        couple_id=couple.id,
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return _auth_out(user)


@router.post(
    "/login",
    response_model=AuthOut,
    summary="Giriş yap",
    description="E-posta ve şifre ile giriş yapar; kullanıcı bilgisi ve token çifti döner.",
)
async def login(payload: LoginIn, db: DbSession) -> AuthOut:
    user = await db.scalar(select(User).where(User.email == payload.email.lower()))
    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="E-posta veya şifre hatalı"
        )
    return _auth_out(user)


@router.post(
    "/refresh",
    response_model=AccessTokenOut,
    summary="Access token yenile",
    description="Geçerli bir refresh token ile yeni bir access token üretir.",
)
async def refresh(payload: RefreshIn, db: DbSession) -> AccessTokenOut:
    try:
        user_id = decode_token(payload.refresh_token, expected_type="refresh")
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Oturum süresi doldu"
        )
    except (jwt.InvalidTokenError, ValueError, KeyError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Geçersiz token"
        )
    user = await db.get(User, user_id)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Kullanıcı bulunamadı"
        )
    return AccessTokenOut(access_token=create_access_token(user.id))


@router.get(
    "/me",
    response_model=MeOut,
    summary="Mevcut kullanıcı",
    description="Token'daki kullanıcıyı ve bağlı olduğu çiftin özetini (partner adı dahil) döner.",
)
async def me(db: DbSession, user: CurrentUser) -> MeOut:
    couple_summary = None
    if user.couple_id is not None:
        couple = await db.get(Couple, user.couple_id)
        if couple is not None:
            partner = await db.scalar(
                select(User).where(User.couple_id == couple.id, User.id != user.id)
            )
            couple_summary = CoupleSummary(
                id=couple.id,
                budget=couple.budget,
                wedding_date=couple.wedding_date,
                invite_code=couple.invite_code,
                partner=PartnerOut(id=partner.id, name=partner.name) if partner else None,
            )
    return MeOut(user=UserOut.model_validate(user), couple=couple_summary)
