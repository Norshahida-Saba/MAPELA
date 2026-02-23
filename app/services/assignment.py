import math

from sqlalchemy.orm import Session

from app import models


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    radius = 6371.0
    lat1_rad = math.radians(lat1)
    lat2_rad = math.radians(lat2)
    delta_lat = math.radians(lat2 - lat1)
    delta_lon = math.radians(lon2 - lon1)

    hav = (
        math.sin(delta_lat / 2) ** 2
        + math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(delta_lon / 2) ** 2
    )
    return 2 * radius * math.atan2(math.sqrt(hav), math.sqrt(1 - hav))


def assign_people_to_shelters(db: Session) -> tuple[int, int]:
    shelters = db.query(models.Shelter).filter(models.Shelter.active.is_(True)).all()
    people = db.query(models.Person).all()

    assigned_count = 0
    unassigned_count = 0

    for person in people:
        if person.assigned_shelter_id is not None:
            continue

        candidates = []
        for shelter in shelters:
            free_slots = shelter.capacity - shelter.current_occupancy
            if free_slots <= 0:
                continue
            distance = haversine_km(
                person.last_latitude,
                person.last_longitude,
                shelter.latitude,
                shelter.longitude,
            )
            candidates.append((distance, shelter))

        if not candidates:
            unassigned_count += 1
            continue

        _, best_shelter = sorted(candidates, key=lambda x: x[0])[0]
        best_shelter.current_occupancy += 1
        person.assigned_shelter_id = best_shelter.id
        assigned_count += 1

    db.commit()
    return assigned_count, unassigned_count
