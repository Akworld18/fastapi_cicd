import pytest


pytestmark = pytest.mark.asyncio


async def make_user(client, name):
    response = await client.post("/accounts/user", json={"username": name, "email": f"{name}@example.com"})
    assert response.status_code == 201
    return response.json()


async def make_employee(client, name, manager_id=None):
    user = await make_user(client, name)
    response = await client.post("/accounts/employee", json={
        "user_id": user["id"], "joining_date": "2025-01-01", "manager_id": manager_id,
    })
    assert response.status_code == 201
    return response.json()


async def test_health(client):
    response = await client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


@pytest.mark.parametrize("payload", [
    {}, {"username": "alice"}, {"email": "alice@example.com"},
    {"username": None, "email": "alice@example.com"},
])
async def test_user_missing_required_fields(client, payload):
    assert (await client.post("/accounts/user", json=payload)).status_code == 422


@pytest.mark.parametrize("username,email", [
    ("alice", "new@example.com"), ("other", "alice@example.com"), ("alice", "alice@example.com"),
])
async def test_user_duplicate_fields(client, username, email):
    await make_user(client, "alice")
    response = await client.post("/accounts/user", json={"username": username, "email": email})
    assert response.status_code == 400
    assert "already exists" in response.json()["detail"]


async def test_user_empty_list(client):
    assert (await client.get("/accounts/users")).status_code == 404


@pytest.mark.parametrize("page,page_size,expected", [(1, 2, ["a", "b"]), (2, 2, ["c"]), (1, 1, ["a"]), (4, 1, [])])
async def test_user_pagination(client, page, page_size, expected):
    for name in ("a", "b", "c"):
        await make_user(client, name)
    response = await client.get("/accounts/users", params={"page": page, "page_size": page_size})
    if not expected:
        assert response.status_code == 404
    else:
        assert response.status_code == 200
        assert [user["username"] for user in response.json()] == expected


@pytest.mark.parametrize("path,params", [
    ("/accounts/users", {"page": 0}), ("/accounts/users", {"page": -1}),
    ("/accounts/users", {"page_size": 0}), ("/accounts/users", {"page_size": "abc"}),
    ("/accounts/employees", {"page": 0}), ("/accounts/employees", {"page_size": 0}),
    ("/accounts/employees", {"page": "abc"}), ("/accounts/employees", {"page_size": -1}),
])
async def test_invalid_pagination(client, path, params):
    assert (await client.get(path, params=params)).status_code == 422


@pytest.mark.parametrize("payload", [
    {}, {"user_id": 1}, {"joining_date": "2025-01-01"},
    {"user_id": "invalid", "joining_date": "2025-01-01"},
    {"user_id": 1, "joining_date": "not-a-date"},
])
async def test_employee_invalid_create(client, payload):
    assert (await client.post("/accounts/employee", json=payload)).status_code == 422


@pytest.mark.parametrize("method", ["get", "patch", "delete"])
async def test_missing_employee(client, method):
    response = await client.request(method, "/accounts/employee/999", **({"json": {}} if method == "patch" else {}))
    assert response.status_code == 404
    assert response.json()["detail"] == "Employee not found"


@pytest.mark.parametrize("payload", [
    {"active": None}, {"joining_date": None}, {"joining_date": "bad-date"}, {"active": "maybe"},
])
async def test_employee_invalid_update(client, payload):
    employee = await make_employee(client, "worker")
    assert (await client.patch(f"/accounts/employee/{employee['id']}", json=payload)).status_code == 422


@pytest.mark.parametrize("payload,field,expected", [
    ({"active": False}, "active", False),
    ({"joining_date": "2026-05-04"}, "joining_date", "2026-05-04"),
])
async def test_employee_update_fields(client, payload, field, expected):
    employee = await make_employee(client, "worker")
    response = await client.patch(f"/accounts/employee/{employee['id']}", json=payload)
    assert response.status_code == 200
    assert response.json()[field] == expected
    assert (await client.get(f"/accounts/employee/{employee['id']}")).json()[field] == expected


async def test_manager_cycle_is_rejected(client):
    manager = await make_employee(client, "manager")
    subordinate = await make_employee(client, "subordinate", manager["id"])
    response = await client.patch(f"/accounts/employee/{manager['id']}", json={"manager_id": subordinate["id"]})
    assert response.status_code == 400
    assert (await client.get(f"/accounts/employee/{manager['id']}")).json()["manager"] is None


async def test_manager_with_subordinates_cannot_be_deleted(client):
    manager = await make_employee(client, "manager")
    await make_employee(client, "subordinate", manager["id"])
    assert (await client.delete(f"/accounts/employee/{manager['id']}")).status_code == 409
    assert (await client.get(f"/accounts/employee/{manager['id']}")).status_code == 200


async def test_empty_employees(client):
    response = await client.get("/accounts/employees")
    assert response.status_code == 200
    assert response.json() == []


@pytest.mark.parametrize("resource", ["onboarding", "attendance"])
async def test_empty_employee_records(client, resource):
    employee = await make_employee(client, "worker")
    response = await client.get(f"/accounts/employee/{employee['id']}/{resource}")
    assert response.status_code == 200
    assert response.json() == []


@pytest.mark.parametrize("payload", [{}, {"onboarding_date": "invalid"}, {"onboarding_date": None}])
async def test_invalid_onboarding(client, payload):
    employee = await make_employee(client, "worker")
    assert (await client.post(f"/accounts/employee/{employee['id']}/onboarding", json=payload)).status_code == 422


async def test_onboarding_default_status(client):
    employee = await make_employee(client, "worker")
    response = await client.post(f"/accounts/employee/{employee['id']}/onboarding", json={"onboarding_date": "2025-02-01"})
    assert response.status_code == 201
    assert response.json()["status"] is False
    assert response.json()["employee_id"] == employee["id"]


@pytest.mark.parametrize("resource", ["onboarding", "attendance"])
async def test_records_are_scoped_to_employee(client, resource):
    first = await make_employee(client, "first")
    second = await make_employee(client, "second")
    payload = {"onboarding_date": "2025-01-01"} if resource == "onboarding" else {
        "date_of_attendance": "2025-01-01", "check_in": "09:00:00", "check_out": "17:00:00"}
    assert (await client.post(f"/accounts/employee/{first['id']}/{resource}", json=payload)).status_code == 201
    assert (await client.get(f"/accounts/employee/{second['id']}/{resource}")).json() == []


@pytest.mark.parametrize("payload", [
    {}, {"date_of_attendance": "2025-01-01", "check_in": "09:00:00"},
    {"date_of_attendance": "invalid", "check_in": "09:00:00", "check_out": "17:00:00"},
    {"date_of_attendance": "2025-01-01", "check_in": "invalid", "check_out": "17:00:00"},
    {"date_of_attendance": "2025-01-01", "check_in": "09:00:00", "check_out": "09:00:00"},
    {"date_of_attendance": "2025-01-01", "check_in": "09:00:00", "check_out": "08:00:00"},
])
async def test_invalid_attendance(client, payload):
    employee = await make_employee(client, "worker")
    assert (await client.post(f"/accounts/employee/{employee['id']}/attendance", json=payload)).status_code == 422


@pytest.mark.parametrize("resource", ["onboarding", "attendance"])
async def test_missing_employee_record_list(client, resource):
    assert (await client.get(f"/accounts/employee/999/{resource}")).status_code == 404


async def test_onboarding_for_missing_employee(client):
    response = await client.post("/accounts/employee/999/onboarding", json={"onboarding_date": "2025-01-01"})
    assert response.status_code == 404
