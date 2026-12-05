import pytest


async def create_employee(client, name, manager_id=None):
    user = await client.post("/accounts/user", json={"username": name, "email": f"{name}@example.com"})
    assert user.status_code == 201
    return await client.post("/accounts/employee", json={
        "user_id": user.json()["id"], "joining_date": "2025-01-01", "manager_id": manager_id,
    })


@pytest.mark.asyncio
async def test_employee_crud_and_pagination(client):
    first = await create_employee(client, "manager")
    assert first.status_code == 201
    manager_id = first.json()["id"]
    assert first.json()["manager"] is None
    second = await create_employee(client, "worker", manager_id)
    assert second.status_code == 201
    worker_id = second.json()["id"]
    assert second.json()["manager"]["user"]["username"] == "manager"
    assert (await client.get(f"/accounts/employee/{worker_id}")).status_code == 200
    page = await client.get("/accounts/employees", params={"page": 2, "page_size": 1})
    assert [item["id"] for item in page.json()] == [worker_id]
    assert (await client.get("/accounts/employees", params={"page": 3, "page_size": 1})).json() == []
    updated = await client.patch(f"/accounts/employee/{worker_id}", json={"active": False, "manager_id": None})
    assert updated.status_code == 200
    assert updated.json()["active"] is False
    assert updated.json()["manager"] is None
    assert (await client.delete(f"/accounts/employee/{worker_id}")).status_code == 204
    assert (await client.get(f"/accounts/employee/{worker_id}")).status_code == 404


@pytest.mark.asyncio
async def test_employee_validation(client):
    assert (await client.post("/accounts/employee", json={"user_id": 999, "joining_date": "2025-01-01"})).status_code == 404
    employee = (await create_employee(client, "worker")).json()
    assert (await client.post("/accounts/employee", json={"user_id": employee["user"]["id"], "joining_date": "2025-01-01"})).status_code == 400
    assert (await client.patch(f"/accounts/employee/{employee['id']}", json={"manager_id": employee["id"]})).status_code == 400
    assert (await client.patch(f"/accounts/employee/{employee['id']}", json={"manager_id": 999})).status_code == 404
    assert (await client.get("/accounts/employees", params={"page": 0})).status_code == 422


@pytest.mark.asyncio
async def test_onboarding_and_attendance(client):
    employee_id = (await create_employee(client, "worker")).json()["id"]
    base = f"/accounts/employee/{employee_id}"
    onboard = await client.post(f"{base}/onboarding", json={"onboarding_date": "2025-01-02", "status": True})
    assert onboard.status_code == 201
    assert (await client.get(f"{base}/onboarding")).json()[0]["id"] == onboard.json()["id"]
    payload = {"date_of_attendance": "2025-01-02", "check_in": "09:00:00", "check_out": "17:00:00"}
    attendance = await client.post(f"{base}/attendance", json=payload)
    assert attendance.status_code == 201
    assert (await client.get(f"{base}/attendance")).json()[0]["id"] == attendance.json()["id"]
    payload["check_out"] = "08:00:00"
    assert (await client.post(f"{base}/attendance", json=payload)).status_code == 422
    assert (await client.get("/accounts/employee/999/onboarding")).status_code == 404
    assert (await client.post("/accounts/employee/999/attendance", json={**payload, "check_out": "17:00:00"})).status_code == 404
    assert (await client.delete(base)).status_code == 409
