"""End-to-end API tests against an in-memory SQLite database.

Run with: pytest
Redis is not required — the cache degrades to a no-op when unreachable.
"""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app

engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture(autouse=True)
def _setup_db():
    Base.metadata.create_all(bind=engine)
    app.dependency_overrides[get_db] = override_get_db
    yield
    Base.metadata.drop_all(bind=engine)
    app.dependency_overrides.clear()


@pytest.fixture
def client():
    # Use context manager so lifespan runs; it only calls init_db on the real
    # engine which is harmless here.
    with TestClient(app) as c:
        yield c


def auth_header(client) -> dict:
    client.post("/api/v1/auth/register", json={"username": "admin", "password": "secret1"})
    resp = client.post(
        "/api/v1/auth/login",
        data={"username": "admin", "password": "secret1"},
    )
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def sample_payload() -> dict:
    return {
        "place": "10km N of Nowhere",
        "magnitude": 4.2,
        "latitude": 34.0,
        "longitude": -118.0,
        "depth_km": 12.3,
    }


def test_health(client):
    assert client.get("/health").json()["status"] == "ok"


def test_public_list_without_auth(client):
    resp = client.get("/api/v1/earthquakes")
    assert resp.status_code == 200
    body = resp.json()
    assert body["page"] == 1
    assert body["page_size"] == 20
    assert body["items"] == []


def test_create_requires_auth(client):
    assert client.post("/api/v1/earthquakes", json=sample_payload()).status_code == 401


def test_crud_flow(client):
    headers = auth_header(client)

    created = client.post("/api/v1/earthquakes", json=sample_payload(), headers=headers)
    assert created.status_code == 201
    eq_id = created.json()["id"]

    got = client.get(f"/api/v1/earthquakes/{eq_id}")
    assert got.status_code == 200
    assert got.json()["place"] == "10km N of Nowhere"

    updated = client.put(
        f"/api/v1/earthquakes/{eq_id}",
        json={"magnitude": 5.5},
        headers=headers,
    )
    assert updated.status_code == 200
    assert updated.json()["magnitude"] == 5.5

    assert client.delete(f"/api/v1/earthquakes/{eq_id}", headers=headers).status_code == 204
    assert client.get(f"/api/v1/earthquakes/{eq_id}").status_code == 404


def test_pagination_caps_at_20(client):
    assert client.get("/api/v1/earthquakes?page_size=50").status_code == 422


def test_filter_by_magnitude(client):
    headers = auth_header(client)
    low = {**sample_payload(), "magnitude": 1.0, "place": "small"}
    high = {**sample_payload(), "magnitude": 6.0, "place": "big"}
    client.post("/api/v1/earthquakes", json=low, headers=headers)
    client.post("/api/v1/earthquakes", json=high, headers=headers)

    resp = client.get("/api/v1/earthquakes?min_magnitude=5")
    places = [i["place"] for i in resp.json()["items"]]
    assert places == ["big"]
