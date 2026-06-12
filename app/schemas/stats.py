from uuid import UUID

from pydantic import BaseModel


class PartnerSpent(BaseModel):
    user_id: UUID
    name: str
    spent: int


class CategoryStats(BaseModel):
    category: str
    total_count: int
    done_count: int
    spent: int
    planned: int


class StatsSummary(BaseModel):
    total_count: int
    done_count: int
    remaining_count: int
    favorite_count: int
    progress_pct: int
    budget: int
    spent: int
    planned: int
    projected: int
    over_budget: bool
    budget_used_pct: int
    spent_by_partner: list[PartnerSpent]
    by_category: list[CategoryStats]
