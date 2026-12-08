"""Account endpoints and JWT cookie authentication."""

import hmac
import os
from datetime import datetime, timedelta, timezone
from typing import Annotated

import bcrypt
import jwt
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import AfterValidator, BaseModel, ConfigDict, Field, field_validator
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from .database import SessionLocal
from .models import User

router = APIRouter(prefix="/auth", tags=["auth"])
COOKIE_NAME = "token"
COOKIE_PATH = "/api/v1"
TOKEN_SECONDS = 20 * 60
JWT_SECRET = os.getenv("JWT_SECRET", "").encode()
COOKIE_SECURE = os.getenv("COOKIE_SECURE", "false").lower() == "true"
if len(JWT_SECRET) < 32:
    raise RuntimeError("Set JWT_SECRET to at least 32 bytes in the project's .env file.")


def validate_password(value: str) -> str:
    if len(value.encode("utf-8")) > 72:
        raise ValueError("Password must fit within bcrypt's 72-byte limit.")
    return value


Password = Annotated[str, Field(min_length=1, max_length=72), AfterValidator(validate_password)]


class Credentials(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: str = Field(max_length=254, pattern=r"^[^@\s\x00]+@[^@\s\x00]+\.[^@\s\x00]+$")
    password: Password

    @field_validator("email", mode="before")
    @classmethod
    def normalize_email(cls, value):
        return value.strip().lower() if isinstance(value, str) else value


class PasswordChange(BaseModel):
    model_config = ConfigDict(extra="forbid")

    current_password: Password
    new_password: Password


def public_user(user: User) -> dict:
    return {"id": user.id, "email": user.email, "role": user.role}


def password_fingerprint(password_hash: str) -> str:
    # Changing the stored password hash invalidates previously issued tokens.
    return hmac.digest(JWT_SECRET, password_hash.encode(), "sha256").hex()


def authenticate(token: str | None) -> dict | None:
    if not token:
        return None
    try:
        claims = jwt.decode(
            token, JWT_SECRET, algorithms=["HS256"],
            options={"require": ["sub", "iat", "exp", "pwd"]},
        )
        user_id = int(claims["sub"])
    except (jwt.InvalidTokenError, ValueError):
        return None
    fingerprint = claims["pwd"]
    if not 1 <= user_id <= 2_147_483_647 or not isinstance(fingerprint, str) or not fingerprint.isascii():
        return None
    with SessionLocal() as session:
        user = session.get(User, user_id)
        if user and hmac.compare_digest(fingerprint, password_fingerprint(user.password_hash)):
            return public_user(user)
    return None


def signed_in_user(request: Request) -> dict:
    user = getattr(request.state, "user", None)
    if user is None:
        raise HTTPException(401, "Sign in required.")
    return user


CurrentUser = Annotated[dict, Depends(signed_in_user)]


def clear_cookie(response: Response) -> None:
    response.delete_cookie(
        COOKIE_NAME, path=COOKIE_PATH, httponly=True,
        secure=COOKIE_SECURE, samesite="strict",
    )


@router.post("/register", status_code=201)
def register(credentials: Credentials):
    password_hash = bcrypt.hashpw(credentials.password.encode(), bcrypt.gensalt()).decode()
    with SessionLocal.begin() as session:
        user = User(email=credentials.email, password_hash=password_hash)
        session.add(user)
        try:
            session.flush()
        except IntegrityError as error:
            if getattr(error.orig, "pgcode", None) == "23505":
                raise HTTPException(400, "Email is already registered.") from error
            raise
        result = public_user(user)
    return {"ok": True, "data": result}


@router.post("/login")
def login(credentials: Credentials, response: Response):
    with SessionLocal() as session:
        user = session.scalar(select(User).where(User.email == credentials.email))
        if user is None or not bcrypt.checkpw(credentials.password.encode(), user.password_hash.encode()):
            raise HTTPException(401, "Invalid email or password.")
        now = datetime.now(timezone.utc)
        token = jwt.encode(
            {
                "sub": str(user.id), "role": user.role, "iat": now,
                "exp": now + timedelta(seconds=TOKEN_SECONDS),
                "pwd": password_fingerprint(user.password_hash),
            },
            JWT_SECRET, algorithm="HS256",
        )
        result = public_user(user)
    response.set_cookie(
        COOKIE_NAME, token, max_age=TOKEN_SECONDS, path=COOKIE_PATH,
        httponly=True, secure=COOKIE_SECURE, samesite="strict",
    )
    response.headers["Cache-Control"] = "no-store"
    return {"ok": True, "data": result}


@router.post("/logout")
def logout(response: Response):
    clear_cookie(response)
    return {"ok": True, "data": None}


@router.get("/me")
def me(user: CurrentUser):
    return {"ok": True, "data": user}


@router.post("/change-password")
def change_password(change: PasswordChange, current_user: CurrentUser, response: Response):
    with SessionLocal.begin() as session:
        user = session.get(User, current_user["id"], with_for_update=True)
        if user is None or not bcrypt.checkpw(change.current_password.encode(), user.password_hash.encode()):
            raise HTTPException(401, "Current password is incorrect.")
        user.password_hash = bcrypt.hashpw(change.new_password.encode(), bcrypt.gensalt()).decode()
    clear_cookie(response)
    return {"ok": True, "data": None}
