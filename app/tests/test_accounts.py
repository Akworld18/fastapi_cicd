import pytest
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

