"""Create, read, replace and delete saved experiment profiles."""

import os
from typing import Annotated, Literal

from cryptography.fernet import Fernet, InvalidToken
from fastapi import APIRouter, Depends, HTTPException, Path, Response
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from .auth import CurrentUser
from .database import SessionLocal
from .models import ExperimentProfile

MAX_ID = 2_147_483_647
RecordID = Annotated[int, Path(gt=0, le=MAX_ID)]

try:
    phone_cipher = Fernet(os.environ["FERNET_KEY"])
except (KeyError, ValueError) as error:
    raise RuntimeError("Set FERNET_KEY to a valid Fernet key in the project's .env file.") from error


def prevent_caching(response: Response) -> None:
    response.headers["Cache-Control"] = "no-store"


router = APIRouter(
    prefix="/records", tags=["records"], dependencies=[Depends(prevent_caching)]
)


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
    contact_phone: str | None = Field(
        default=None, min_length=3, max_length=32, pattern=r"^\+?[0-9][0-9 ()-]*$"
    )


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


def profile_values(profile: ProfileInput) -> dict:
    values = profile.model_dump(exclude={"contact_phone"})
    values["contact_phone_encrypted"] = (
        phone_cipher.encrypt(profile.contact_phone.encode()) if profile.contact_phone else None
    )
    return values


def profile_output(record: ExperimentProfile) -> ProfileOutput:
    phone = None
    if record.contact_phone_encrypted is not None:
        try:
            phone = phone_cipher.decrypt(record.contact_phone_encrypted).decode()
        except (InvalidToken, UnicodeDecodeError) as error:
            raise HTTPException(500, "Could not read the stored contact phone.") from error
    return ProfileOutput.model_validate(record).model_copy(update={"contact_phone": phone})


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
def list_profiles(user: CurrentUser, session: DatabaseSession):
    profiles = session.scalars(
        select(ExperimentProfile)
        .where(ExperimentProfile.owner_id == user["id"])
        .order_by(ExperimentProfile.id)
    ).all()
    return {"data": [profile_output(profile) for profile in profiles]}


@router.post("", status_code=201, response_model=ProfileResponse)
def create_profile(profile: ProfileInput, user: CurrentUser, session: DatabaseSession):
    record = ExperimentProfile(owner_id=user["id"], **profile_values(profile))
    session.add(record)
    session.flush()
    result = profile_output(record)
    session.commit()
    return {"data": result}


@router.get("/{record_id}", response_model=ProfileResponse)
def get_profile(record_id: RecordID, user: CurrentUser, session: DatabaseSession):
    return {"data": profile_output(find_profile(session, record_id, user["id"]))}


@router.put("/{record_id}", response_model=ProfileResponse)
def replace_profile(
    record_id: RecordID, profile: ProfileInput, user: CurrentUser, session: DatabaseSession
):
    record = find_profile(session, record_id, user["id"])
    for field, value in profile_values(profile).items():
        setattr(record, field, value)
    result = profile_output(record)
    session.commit()
    return {"data": result}


@router.delete("/{record_id}")
def delete_profile(record_id: RecordID, user: CurrentUser, session: DatabaseSession):
    session.delete(find_profile(session, record_id, user["id"]))
    session.commit()
    return {"ok": True, "data": {"id": record_id}}
