import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import async_sessionmaker,AsyncSession, create_async_engine
from app.database import get_db,Base
from app.main import app

@pytest_asyncio.fixture
async def client():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    session_factory = async_sessionmaker(engine,expire_on_commit = False)

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async def override_get_db() -> AsyncSession:
        async with session_factory() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    try:
        async with AsyncClient(app = app, transport = ASGITransport(app=app), base_url="http://test") as ac:
            yield ac
    finally:
        app.dependency_overrides[get_db] = None
        await engine.dispose()


@pytest.mark.asyncio
async def test_create_account(client):
    response = await client.post("/accounts/user",json = {"username": "manoj", "email": "manoj@example.com"})
    assert response.status_code == 201
    data = response.json()
    assert data["username"] == "manoj"
    assert data["email"] == "manoj@example.com"
    assert "id" in data
    user = await client.get(f"/accounts/users")
    assert user.status_code == 200
    user_data = user.json()
    assert any(u["username"] == "manoj" and u["email"] == "manoj@example.com" for u in user_data)

@pytest.mark.asyncio
async def test_dublicate_user(client):
    user =  {"username": "balaji", "email": "balaji@example.com"}
    first = await client.post("/accounts/user",json = user)
    second = await client.post("/accounts/user",json = user)
    assert first.status_code == 201
    assert second.status_code == 400
    assert second.json()["detail"] == ("User with this email or username already exists")

