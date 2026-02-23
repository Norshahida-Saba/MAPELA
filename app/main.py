from datetime import datetime, timezone

from fastapi import Depends, FastAPI, HTTPException
from sqlalchemy.orm import Session

from app import models, schemas
from app.config import settings
from app.database import Base, engine, get_db
from app.services.assignment import assign_people_to_shelters
from app.services.broadcast import send_assignment_sms
from app.services.unacast_client import UnacastClient

Base.metadata.create_all(bind=engine)
app = FastAPI(title=settings.app_name)


@app.get("/health")
def health():
    return {"status": "ok", "env": settings.app_env}


@app.post("/shelters", response_model=schemas.ShelterOut)
def create_shelter(payload: schemas.ShelterCreate, db: Session = Depends(get_db)):
    shelter = models.Shelter(
        name=payload.name,
        latitude=payload.latitude,
        longitude=payload.longitude,
        capacity=payload.capacity,
        current_occupancy=payload.current_occupancy,
    )
    db.add(shelter)
    db.commit()
    db.refresh(shelter)
    return shelter


@app.get("/shelters", response_model=list[schemas.ShelterOut])
def list_shelters(db: Session = Depends(get_db)):
    return db.query(models.Shelter).all()


@app.patch("/shelters/{shelter_id}", response_model=schemas.ShelterOut)
def update_shelter_occupancy(
    shelter_id: int,
    payload: schemas.ShelterUpdateOccupancy,
    db: Session = Depends(get_db),
):
    shelter = db.query(models.Shelter).filter(models.Shelter.id == shelter_id).first()
    if shelter is None:
        raise HTTPException(status_code=404, detail="Shelter not found")

    shelter.current_occupancy = payload.current_occupancy
    db.commit()
    db.refresh(shelter)
    return shelter


@app.post("/locations/ingest")
def ingest_locations(payload: schemas.IngestPayload, db: Session = Depends(get_db)):
    upserted = 0
    for point in payload.points:
        person = (
            db.query(models.Person)
            .filter(models.Person.external_user_id == point.user_id)
            .first()
        )
        if person is None:
            person = models.Person(
                external_user_id=point.user_id,
                phone_number=point.phone_number,
                last_latitude=point.latitude,
                last_longitude=point.longitude,
                last_seen_at=point.timestamp or datetime.now(timezone.utc),
            )
            db.add(person)
        else:
            person.last_latitude = point.latitude
            person.last_longitude = point.longitude
            person.phone_number = point.phone_number or person.phone_number
            person.last_seen_at = point.timestamp or datetime.now(timezone.utc)
            person.assigned_shelter_id = None
        upserted += 1

    db.commit()
    return {"upserted": upserted}


@app.post("/locations/pull-unacast")
def pull_from_unacast(db: Session = Depends(get_db)):
    client = UnacastClient()
    points = client.fetch_locations()
    if not points:
        return {"fetched": 0, "note": "No API key configured or no data returned"}

    payload = schemas.IngestPayload(points=points)
    ingest_locations(payload, db)
    return {"fetched": len(points)}


@app.post("/assignments/run", response_model=schemas.AssignmentRunResponse)
def run_assignments(db: Session = Depends(get_db)):
    assigned_count, unassigned_count = assign_people_to_shelters(db)
    return schemas.AssignmentRunResponse(
        assigned_count=assigned_count,
        unassigned_count=unassigned_count,
    )


@app.get("/assignments", response_model=list[schemas.AssignmentOut])
def list_assignments(db: Session = Depends(get_db)):
    people = db.query(models.Person).all()
    return [
        schemas.AssignmentOut(
            person_id=person.id,
            external_user_id=person.external_user_id,
            phone_number=person.phone_number,
            assigned_shelter_id=person.assigned_shelter_id,
        )
        for person in people
    ]


@app.post("/broadcast/run")
def broadcast_all(db: Session = Depends(get_db)):
    people = db.query(models.Person).filter(models.Person.assigned_shelter_id.is_not(None)).all()

    results = []
    for person in people:
        status, details = send_assignment_sms(db, person)
        results.append(
            {
                "person_id": person.id,
                "status": status,
                "details": details,
            }
        )

    return {"count": len(results), "results": results}


@app.post("/broadcast/{person_id}", response_model=schemas.BroadcastResult)
def broadcast_one(person_id: int, db: Session = Depends(get_db)):
    person = db.query(models.Person).filter(models.Person.id == person_id).first()
    if person is None:
        raise HTTPException(status_code=404, detail="Person not found")

    status, details = send_assignment_sms(db, person)
    return schemas.BroadcastResult(person_id=person_id, status=status, details=details)
