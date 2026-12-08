"""Create, read, replace and delete saved experiment profiles."""

from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Path, Query, Request
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from .database import SessionLocal
from .models import ExperimentProfile, User

MAX_ID = 2_147_483_647
OwnerID = Annotated[int, Query(gt=0, le=MAX_ID)]
RecordID = Annotated[int, Path(gt=0, le=MAX_ID)]


def loopback_only(request: Request) -> None:
    # Until authentication is added, expose development records only to this PC.
    if request.client is None or request.client.host != "127.0.0.1":
        raise HTTPException(403, "Records are currently available over loopback only.")


router = APIRouter(prefix="/records", tags=["records"], dependencies=[Depends(loopback_only)])


def get_session():
    with SessionLocal() as session:
        yield session


DatabaseSession = Annotated[Session, Depends(get_session)]


class ProfileInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    name: str = Field(min_length=1, max_length=100, pattern=r"^[^\x00]+$")
    protocol: Literal["tcp", "udp"]
    latency_ms: int = Field(ge=0, le=2_147_483_647)
    packet_loss_pct: float = Field(ge=0, le=100)
    bandwidth_kbps: int | None = Field(default=None, gt=0, le=2_147_483_647)
    duration_seconds: int = Field(gt=0, le=2_147_483_647)


class ProfileOutput(ProfileInput):
    model_config = ConfigDict(from_attributes=True)

    id: int
    owner_id: int


class ProfileResponse(BaseModel):
    ok: Literal[True] = True
    data: ProfileOutput


class ProfileListResponse(BaseModel):
    ok: Literal[True] = True
    data: list[ProfileOutput]


def find_profile(session: Session, record_id: int, owner_id: int) -> ExperimentProfile:
    profile = session.scalar(
        select(ExperimentProfile).where(
            ExperimentProfile.id == record_id, ExperimentProfile.owner_id == owner_id
        )
    )
    if profile is None:
        raise HTTPException(404, "Experiment profile not found.")
    return profile


@router.get("", response_model=ProfileListResponse)
def list_profiles(owner_id: OwnerID, session: DatabaseSession):
    profiles = session.scalars(
        select(ExperimentProfile)
        .where(ExperimentProfile.owner_id == owner_id)
        .order_by(ExperimentProfile.id)
    ).all()
    return {"data": profiles}


@router.post("", status_code=201, response_model=ProfileResponse)
def create_profile(profile: ProfileInput, owner_id: OwnerID, session: DatabaseSession):
    if session.get(User, owner_id) is None:
        raise HTTPException(404, "Owner not found.")
    record = ExperimentProfile(owner_id=owner_id, **profile.model_dump())
    session.add(record)
    session.flush()
    result = ProfileOutput.model_validate(record)
    session.commit()
    return {"data": result}


@router.get("/{record_id}", response_model=ProfileResponse)
def get_profile(record_id: RecordID, owner_id: OwnerID, session: DatabaseSession):
    return {"data": find_profile(session, record_id, owner_id)}


@router.put("/{record_id}", response_model=ProfileResponse)
def replace_profile(
    record_id: RecordID, profile: ProfileInput, owner_id: OwnerID, session: DatabaseSession
):
    record = find_profile(session, record_id, owner_id)
    for field, value in profile.model_dump().items():
        setattr(record, field, value)
    result = ProfileOutput.model_validate(record)
    session.commit()
    return {"data": result}


@router.delete("/{record_id}")
def delete_profile(record_id: RecordID, owner_id: OwnerID, session: DatabaseSession):
    session.delete(find_profile(session, record_id, owner_id))
    session.commit()
    return {"ok": True, "data": {"id": record_id}}
