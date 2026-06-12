import math

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Couple, Product, User
from app.schemas.category import CATEGORIES
from app.schemas.stats import CategoryStats, PartnerSpent, StatsSummary


def _round_half_up(value: float) -> int:
    # Dart'in .round() davranisiyla ayni (Python round() banker's rounding yapar)
    return math.floor(value + 0.5)


async def compute_summary(db: AsyncSession, couple: Couple) -> StatsSummary:
    products = (
        await db.scalars(select(Product).where(Product.couple_id == couple.id))
    ).all()
    users = (
        await db.scalars(
            select(User).where(User.couple_id == couple.id).order_by(User.created_at)
        )
    ).all()

    total_count = len(products)
    done = [p for p in products if p.is_done]
    done_count = len(done)
    favorite_count = sum(1 for p in products if p.is_favorite)

    spent = sum(p.price for p in done)
    planned = sum(p.price for p in products if not p.is_done)
    projected = spent + planned

    progress_pct = 0 if total_count == 0 else _round_half_up(done_count / total_count * 100)
    budget_used_pct = (
        0
        if couple.budget == 0
        else _round_half_up(min(max(spent / couple.budget, 0.0), 1.0) * 100)
    )

    spent_by_partner = [
        PartnerSpent(
            user_id=u.id,
            name=u.name,
            spent=sum(p.price for p in done if p.added_by == u.id),
        )
        for u in users
    ]

    by_category = []
    for cat in CATEGORIES:
        cat_products = [p for p in products if p.category == cat]
        if not cat_products:
            continue
        by_category.append(
            CategoryStats(
                category=cat,
                total_count=len(cat_products),
                done_count=sum(1 for p in cat_products if p.is_done),
                spent=sum(p.price for p in cat_products if p.is_done),
                planned=sum(p.price for p in cat_products if not p.is_done),
            )
        )

    return StatsSummary(
        total_count=total_count,
        done_count=done_count,
        remaining_count=total_count - done_count,
        favorite_count=favorite_count,
        progress_pct=progress_pct,
        budget=couple.budget,
        spent=spent,
        planned=planned,
        projected=projected,
        over_budget=projected > couple.budget,
        budget_used_pct=budget_used_pct,
        spent_by_partner=spent_by_partner,
        by_category=by_category,
    )
