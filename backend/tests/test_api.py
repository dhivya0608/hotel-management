"""Integration tests. Needs a disposable Postgres DB in TEST_DATABASE_URL."""
import os
import pytest

url = os.getenv("TEST_DATABASE_URL")
if not url:
    pytest.skip("set TEST_DATABASE_URL to a disposable database", allow_module_level=True)
os.environ["DATABASE_URL"] = url
os.environ.setdefault("JWT_SECRET", "test-secret-key-that-is-long-enough")

from fastapi.testclient import TestClient
from app import models as m
from app.auth import hash_password
from app.db import Base, SessionLocal, engine
from app.main import app


@pytest.fixture
def c():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        db.add(m.User(email="a@test.dev", password_hash=hash_password("password1"), role="admin"))
        db.commit()
    client = TestClient(app)
    r = client.post("/api/auth/login", data={"username": "a@test.dev", "password": "password1"})
    client.headers["Authorization"] = f"Bearer {r.json()['access_token']}"
    client.post("/api/guests", json=dict(name="A", email="a@example.com", phone="1", country="IN"))
    client.post("/api/rooms", json=dict(number="101", type="standard", price=1000))
    return client


def book(c, start=10, end=12):
    return c.post("/api/reservations", json=dict(
        guest_id=1, room_id=1, check_in=f"2030-01-{start}", check_out=f"2030-01-{end}"))


def test_requires_auth(c):
    c.headers.pop("Authorization")
    assert c.get("/api/guests").status_code == 401


def test_no_double_booking(c):
    assert book(c).status_code == 201
    assert book(c, 11, 13).status_code == 409
    assert book(c, 12, 14).status_code == 201


def test_invalid_dates(c):
    assert book(c, 12, 10).status_code == 422


def test_full_stay(c):
    book(c)
    assert c.post("/api/reservations/1/check-in").status_code == 200
    assert c.post("/api/reservations/1/check-out").status_code == 200
    assert float(c.get("/api/invoices").json()[0]["total"]) == 2240
    assert c.get("/api/rooms").json()[0]["status"] == "dirty"
    task = c.get("/api/housekeeping").json()[0]
    task["status"] = "done"
    assert c.put(f"/api/housekeeping/{task['id']}", json=task).status_code == 200
    assert c.get("/api/rooms").json()[0]["status"] == "available"


def test_no_overpayment(c):
    book(c)
    c.post("/api/reservations/1/check-in")
    c.post("/api/reservations/1/check-out")
    pay = lambda a: c.post("/api/payments", json=dict(invoice_id=1, amount=a, method="upi"))
    assert pay(2000).status_code == 201
    assert pay(500).status_code == 409
    assert pay(240).status_code == 201
