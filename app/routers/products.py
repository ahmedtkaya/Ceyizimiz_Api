from uuid import UUID

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import select

from app.core.deps import CurrentCouple, CurrentUser, DbSession
from app.models import Product, User
from app.schemas.category import CategoryEnum
from app.schemas.product import ProductCreate, ProductOut, ProductUpdate

router = APIRouter(prefix="/products", tags=["products"])


def _product_out(product: Product, added_by_name: str) -> ProductOut:
    return ProductOut(
        id=product.id,
        name=product.name,
        category=product.category,
        price=product.price,
        store=product.store,
        note=product.note,
        is_favorite=product.is_favorite,
        is_done=product.is_done,
        added_by=product.added_by,
        added_by_name=added_by_name,
        created_at=product.created_at,
    )


async def _get_owned_product(db: DbSession, couple_id, product_id: UUID) -> Product:
    product = await db.scalar(
        select(Product).where(Product.id == product_id, Product.couple_id == couple_id)
    )
    if product is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ürün bulunamadı")
    return product


async def _added_by_name(db: DbSession, user_id) -> str:
    return await db.scalar(select(User.name).where(User.id == user_id)) or ""


@router.get(
    "",
    response_model=list[ProductOut],
    summary="Ürünleri listele",
    description=(
        "Çiftin ürünlerini listeler. `category`, `is_favorite`, `is_done` ile filtrelenebilir; "
        "`limit`/`offset` ile sayfalanır. Sıralama her zaman eklenme tarihine göre yeniden eskiyedir."
    ),
)
async def list_products(
    db: DbSession,
    couple: CurrentCouple,
    category: CategoryEnum | None = None,
    is_favorite: bool | None = None,
    is_done: bool | None = None,
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
) -> list[ProductOut]:
    query = (
        select(Product, User.name)
        .join(User, Product.added_by == User.id)
        .where(Product.couple_id == couple.id)
    )
    if category is not None:
        query = query.where(Product.category == category.value)
    if is_favorite is not None:
        query = query.where(Product.is_favorite == is_favorite)
    if is_done is not None:
        query = query.where(Product.is_done == is_done)
    query = query.order_by(Product.created_at.desc()).limit(limit).offset(offset)

    rows = (await db.execute(query)).all()
    return [_product_out(product, name) for product, name in rows]


@router.post(
    "",
    response_model=ProductOut,
    status_code=status.HTTP_201_CREATED,
    summary="Ürün ekle",
    description="Çeyiz listesine yeni ürün ekler. Ekleyen partner token'dan belirlenir.",
)
async def create_product(
    payload: ProductCreate, db: DbSession, user: CurrentUser, couple: CurrentCouple
) -> ProductOut:
    product = Product(
        couple_id=couple.id,
        name=payload.name,
        category=payload.category.value,
        price=payload.price,
        store=payload.store,
        note=payload.note,
        added_by=user.id,
    )
    db.add(product)
    await db.commit()
    await db.refresh(product)
    return _product_out(product, user.name)


@router.get(
    "/{product_id}",
    response_model=ProductOut,
    summary="Ürün detayı",
    description="Tek bir ürünün detayını, ekleyen partnerin adıyla birlikte döner.",
)
async def get_product(product_id: UUID, db: DbSession, couple: CurrentCouple) -> ProductOut:
    product = await _get_owned_product(db, couple.id, product_id)
    return _product_out(product, await _added_by_name(db, product.added_by))


@router.patch(
    "/{product_id}",
    response_model=ProductOut,
    summary="Ürünü güncelle",
    description=(
        "Ürün alanlarını günceller. Favori işaretleme (`is_favorite`) ve alındı "
        "işaretleme (`is_done`) de bu endpoint ile yapılır."
    ),
)
async def update_product(
    product_id: UUID, payload: ProductUpdate, db: DbSession, couple: CurrentCouple
) -> ProductOut:
    product = await _get_owned_product(db, couple.id, product_id)
    data = payload.model_dump(exclude_unset=True)
    if "category" in data and data["category"] is not None:
        data["category"] = data["category"].value
    for field, value in data.items():
        setattr(product, field, value)
    await db.commit()
    await db.refresh(product)
    return _product_out(product, await _added_by_name(db, product.added_by))


@router.delete(
    "/{product_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Ürünü sil",
    description="Ürünü kalıcı olarak siler.",
)
async def delete_product(product_id: UUID, db: DbSession, couple: CurrentCouple) -> None:
    product = await _get_owned_product(db, couple.id, product_id)
    await db.delete(product)
    await db.commit()
