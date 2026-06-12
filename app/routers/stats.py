from fastapi import APIRouter

from app.core.deps import CurrentCouple, DbSession
from app.schemas.stats import StatsSummary
from app.services.stats import compute_summary

router = APIRouter(prefix="/stats", tags=["stats"])


@router.get(
    "/summary",
    response_model=StatsSummary,
    summary="İstatistik özeti",
    description=(
        "Ana sayfa ve bütçe ekranları için tüm türev istatistikleri tek seferde döner: "
        "ilerleme, harcanan/planlanan/projeksiyon, partner ve kategori bazında dağılım."
    ),
)
async def stats_summary(db: DbSession, couple: CurrentCouple) -> StatsSummary:
    return await compute_summary(db, couple)
