import uuid

from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Couple, Product, User


async def _partner_id(db: AsyncSession, couple_id: uuid.UUID, user_id: uuid.UUID) -> uuid.UUID | None:
    return await db.scalar(
        select(User.id).where(User.couple_id == couple_id, User.id != user_id)
    )


async def delete_account(db: AsyncSession, user: User) -> None:
    """Kullaniciyi kalici olarak siler.

    Partneri olan ciftlerde ortak liste korunur: kullanicinin ekledigi urunler
    partnere devredilir (products.added_by zorunlu bir FK oldugu icin bos
    birakilamaz). Kullanicinin tek basina oldugu ciftler urunleriyle silinir.

    Kullanici baska bir cifte katilmis olabilecegi icin sadece bagli oldugu
    cift degil, urun ekledigi tum ciftler taranir; aksi halde geride kalan
    urunler silinen kullaniciya referans verip FK ihlaline yol acar.
    """
    couple_ids = set(
        await db.scalars(
            select(Product.couple_id).where(Product.added_by == user.id).distinct()
        )
    )
    if user.couple_id is not None:
        couple_ids.add(user.couple_id)

    empty_couple_ids = []
    for couple_id in couple_ids:
        partner_id = await _partner_id(db, couple_id, user.id)
        if partner_id is not None:
            await db.execute(
                update(Product)
                .where(Product.couple_id == couple_id, Product.added_by == user.id)
                .values(added_by=partner_id)
            )
        else:
            await db.execute(delete(Product).where(Product.couple_id == couple_id))
            empty_couple_ids.append(couple_id)

    await db.delete(user)
    await db.flush()

    if empty_couple_ids:
        await db.execute(delete(Couple).where(Couple.id.in_(empty_couple_ids)))

    await db.commit()
