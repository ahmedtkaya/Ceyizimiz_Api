"""Demo seed: Elif & Mert çifti, bütçe 250.000 TL, düğün 2026-06-14, 16 ürün.

Kullanım: python -m scripts.seed
İdempotenttir: elif@example.com zaten kayıtlıysa hiçbir şey yapmaz.
"""

import asyncio
from datetime import date, timedelta

from sqlalchemy import select

from app.db import async_session_factory, engine
from app.core.security import hash_password
from app.models import Base, Couple, Product, User
from app.models.base import utcnow
from app.services.invite import generate_invite_code
from scripts.seed_data import SEED_PRODUCTS

ELIF_EMAIL = "elif@example.com"
MERT_EMAIL = "mert@example.com"
PASSWORD = "sifre123"


async def main() -> None:
    # SQLite ile hizli baslangic icin; Postgres'te alembic ile olusan tablolara dokunmaz
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with async_session_factory() as db:
        existing = await db.scalar(select(User.id).where(User.email == ELIF_EMAIL))
        if existing is not None:
            print("Seed verisi zaten mevcut, atlanıyor.")
            return

        couple = Couple(
            budget=250000,
            wedding_date=date(2026, 6, 14),
            invite_code=await generate_invite_code(db),
        )
        db.add(couple)
        await db.flush()

        password_hash = hash_password(PASSWORD)
        elif_user = User(email=ELIF_EMAIL, password_hash=password_hash, name="Elif", couple_id=couple.id)
        mert_user = User(email=MERT_EMAIL, password_hash=password_hash, name="Mert", couple_id=couple.id)
        db.add_all([elif_user, mert_user])
        await db.flush()

        by_user = {"p1": elif_user.id, "p2": mert_user.id}
        base_time = utcnow() - timedelta(minutes=len(SEED_PRODUCTS))
        for i, item in enumerate(SEED_PRODUCTS):
            ts = base_time + timedelta(minutes=i)
            db.add(
                Product(
                    couple_id=couple.id,
                    name=item["name"],
                    category=item["category"],
                    price=item["price"],
                    store=item["store"],
                    note=item["note"],
                    is_favorite=item["is_favorite"],
                    is_done=item["is_done"],
                    added_by=by_user[item["by"]],
                    created_at=ts,
                    updated_at=ts,
                )
            )

        await db.commit()
        print(f"Seed tamamlandı: Elif & Mert, {len(SEED_PRODUCTS)} ürün.")
        print(f"Giriş: {ELIF_EMAIL} / {PASSWORD}  |  {MERT_EMAIL} / {PASSWORD}")
        print(f"Davet kodu: {couple.invite_code}")

    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
