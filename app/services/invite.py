import secrets
import string

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Couple, User

# Karistirilmasi kolay karakterler (0/O, 1/I/L) davet kodunda kullanilmaz
_CODE_ALPHABET = "".join(c for c in string.ascii_uppercase + string.digits if c not in "0O1IL")
INVITE_CODE_LENGTH = 8
MAX_COUPLE_SIZE = 2


async def generate_invite_code(db: AsyncSession) -> str:
    for _ in range(20):
        code = "".join(secrets.choice(_CODE_ALPHABET) for _ in range(INVITE_CODE_LENGTH))
        exists = await db.scalar(select(Couple.id).where(Couple.invite_code == code))
        if exists is None:
            return code
    raise RuntimeError("Benzersiz davet kodu üretilemedi")


async def create_couple(db: AsyncSession) -> Couple:
    couple = Couple(invite_code=await generate_invite_code(db))
    db.add(couple)
    await db.flush()
    return couple


async def get_couple_by_invite_code(db: AsyncSession, invite_code: str) -> Couple:
    couple = await db.scalar(select(Couple).where(Couple.invite_code == invite_code))
    if couple is None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="Geçersiz davet kodu"
        )
    return couple


async def member_count(db: AsyncSession, couple_id) -> int:
    return await db.scalar(select(func.count(User.id)).where(User.couple_id == couple_id)) or 0


async def join_couple(db: AsyncSession, user: User, invite_code: str) -> Couple:
    """Kullanıcıyı davet kodundaki couple'a bağlar.

    Couple doluysa 409 döner. Kullanıcı kendi başına olduğu boş bir couple'da
    ise o couple (ürünleriyle birlikte) silinir.
    """
    couple = await get_couple_by_invite_code(db, invite_code)

    if user.couple_id == couple.id:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="Zaten bu çiftin üyesisiniz"
        )
    if await member_count(db, couple.id) >= MAX_COUPLE_SIZE:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="Bu çift zaten iki kişiden oluşuyor"
        )

    old_couple_id = user.couple_id
    user.couple_id = couple.id
    await db.flush()

    if old_couple_id is not None and await member_count(db, old_couple_id) == 0:
        old_couple = await db.get(Couple, old_couple_id)
        if old_couple is not None:
            await db.delete(old_couple)
            await db.flush()

    return couple
