from fastapi.testclient import TestClient

from app import models
from app.database import SessionLocal
from app.main import app


def _reset_demo_db() -> None:
    db = SessionLocal()
    try:
        db.query(models.AssignmentLog).delete()
        db.query(models.Person).delete()
        db.query(models.Shelter).delete()
        db.commit()
    finally:
        db.close()


def test_end_to_end_smoke_flow() -> None:
    _reset_demo_db()
    client = TestClient(app)

    health = client.get("/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"

    shelter = client.post(
        "/shelters",
        json={
            "name": "Central Shelter",
            "latitude": 60.1708,
            "longitude": 24.9375,
            "capacity": 2,
            "current_occupancy": 0,
        },
    )
    assert shelter.status_code == 200

    ingest = client.post(
        "/locations/ingest",
        json={
            "points": [
                {
                    "user_id": "u1",
                    "latitude": 60.1709,
                    "longitude": 24.9377,
                    "phone_number": "+358401234567",
                },
                {
                    "user_id": "u2",
                    "latitude": 60.171,
                    "longitude": 24.9378,
                    "phone_number": "+358401234568",
                },
                {
                    "user_id": "u3",
                    "latitude": 60.1711,
                    "longitude": 24.9379,
                    "phone_number": "+358401234569",
                },
            ]
        },
    )
    assert ingest.status_code == 200
    assert ingest.json()["upserted"] == 3

    assignments_run = client.post("/assignments/run")
    assert assignments_run.status_code == 200
    assert assignments_run.json()["assigned_count"] == 2
    assert assignments_run.json()["unassigned_count"] == 1

    assignments = client.get("/assignments")
    assert assignments.status_code == 200
    assigned = [row for row in assignments.json() if row["assigned_shelter_id"] is not None]
    assert len(assigned) == 2

    broadcast_all = client.post("/broadcast/run")
    assert broadcast_all.status_code == 200
    broadcast_body = broadcast_all.json()
    assert broadcast_body["count"] == 2
    assert all(item["status"] == "simulated" for item in broadcast_body["results"])


def test_broadcast_run_not_shadowed_by_dynamic_route() -> None:
    _reset_demo_db()
    client = TestClient(app)

    response = client.post("/broadcast/run")
    assert response.status_code == 200
    assert response.json()["count"] == 0