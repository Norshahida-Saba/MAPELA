import requests
from sqlalchemy.orm import Session

from app import models
from app.config import settings


def build_message(person: models.Person, shelter: models.Shelter) -> str:
    return (
        f"Emergency instruction: go to shelter '{shelter.name}' "
        f"located at ({shelter.latitude}, {shelter.longitude})."
    )


def send_assignment_sms(db: Session, person: models.Person) -> tuple[str, str]:
    if not person.assigned_shelter_id:
        return "skipped", "No assigned shelter"

    shelter = db.get(models.Shelter, person.assigned_shelter_id)
    if shelter is None:
        return "failed", "Assigned shelter not found"

    message = build_message(person, shelter)

    if settings.sms_dry_run or not settings.twilio_account_sid:
        _create_log(db, person.id, shelter.id, message, "simulated")
        return "simulated", message

    if not person.phone_number:
        return "failed", "No phone number for person"

    twilio_url = (
        f"https://api.twilio.com/2010-04-01/Accounts/"
        f"{settings.twilio_account_sid}/Messages.json"
    )
    response = requests.post(
        twilio_url,
        auth=(settings.twilio_account_sid, settings.twilio_auth_token),
        data={
            "To": person.phone_number,
            "From": settings.twilio_from_phone,
            "Body": message,
        },
        timeout=20,
    )

    status = "sent" if response.ok else "failed"
    _create_log(db, person.id, shelter.id, message, status)
    details = "Message sent" if response.ok else response.text
    return status, details


def _create_log(db: Session, person_id: int, shelter_id: int, message: str, status: str) -> None:
    log = models.AssignmentLog(
        person_id=person_id,
        shelter_id=shelter_id,
        message=message,
        status=status,
    )
    db.add(log)
    db.commit()
