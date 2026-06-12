from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.routers import auth, categories, couple, products, stats, users

app = FastAPI(
    title="Çeyizimiz API",
    description="Çeyizimiz uygulamasının backend API'si — çiftlerin çeyiz listesini birlikte yönetmesini sağlar.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

API_PREFIX = "/api/v1"
app.include_router(auth.router, prefix=API_PREFIX)
app.include_router(couple.router, prefix=API_PREFIX)
app.include_router(users.router, prefix=API_PREFIX)
app.include_router(products.router, prefix=API_PREFIX)
app.include_router(stats.router, prefix=API_PREFIX)
app.include_router(categories.router, prefix=API_PREFIX)


@app.get("/health", tags=["health"], summary="Sağlık kontrolü")
async def health() -> dict:
    return {"status": "ok"}
