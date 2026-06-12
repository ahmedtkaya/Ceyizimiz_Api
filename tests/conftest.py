import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from app.db import get_db
from app.main import app
from app.models import Base


@pytest_asyncio.fixture
async def db_factory():
    engine = create_async_engine(
        "sqlite+aiosqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    factory = async_sessionmaker(engine, expire_on_commit=False)
    yield factory
    await engine.dispose()


@pytest_asyncio.fixture
async def client(db_factory):
    async def override_get_db():
        async with db_factory() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        yield c
    app.dependency_overrides.clear()


async def register(client, email, name, password="sifre123", invite_code=None):
    payload = {"email": email, "password": password, "name": name}
    if invite_code is not None:
        payload["invite_code"] = invite_code
    return await client.post("/api/v1/auth/register", json=payload)


def auth_headers(register_response) -> dict:
    return {"Authorization": f"Bearer {register_response.json()['access_token']}"}


async def register_couple(client):
    """Elif kayıt olur, Mert davet koduyla katılır; (elif_headers, mert_headers) döner."""
    r1 = await register(client, "elif@example.com", "Elif")
    assert r1.status_code == 201
    h1 = auth_headers(r1)
    invite_code = (await client.get("/api/v1/couple", headers=h1)).json()["invite_code"]
    r2 = await register(client, "mert@example.com", "Mert", invite_code=invite_code)
    assert r2.status_code == 201
    return h1, auth_headers(r2)
