from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ShelterCreate(BaseModel):
    name: str
    latitude: float
    longitude: float
    capacity: int = Field(ge=1)
    current_occupancy: int = Field(default=0, ge=0)


class ShelterUpdateOccupancy(BaseModel):
    current_occupancy: int = Field(ge=0)


class ShelterOut(BaseModel):
    id: int
    name: str
    latitude: float
    longitude: float
    capacity: int
    current_occupancy: int
    active: bool

    model_config = ConfigDict(from_attributes=True)


class LocationPoint(BaseModel):
    user_id: str
    latitude: float
    longitude: float
    phone_number: str = ""
    timestamp: datetime | None = None


class IngestPayload(BaseModel):
    points: list[LocationPoint]


class AssignmentRunResponse(BaseModel):
    assigned_count: int
    unassigned_count: int


class AssignmentOut(BaseModel):
    person_id: int
    external_user_id: str
    phone_number: str
    assigned_shelter_id: int | None


class BroadcastResult(BaseModel):
    person_id: int
    status: str
    details: str
