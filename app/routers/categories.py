from fastapi import APIRouter

from app.schemas.category import CATEGORIES

router = APIRouter(prefix="/categories", tags=["categories"])


@router.get(
    "",
    response_model=list[str],
    summary="Kategorileri listele",
    description="Sabit kategori listesini döner (kullanıcı kategori ekleyemez).",
)
async def list_categories() -> list[str]:
    return CATEGORIES
