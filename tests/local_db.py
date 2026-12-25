"""Verify or clean only users registered by the current local browser test."""
import json
import re
import sys

from sqlalchemy import select

from backend.app.database import SessionLocal
from backend.app.models import ExperimentProfile, User
from backend.app.records import phone_cipher


def run(action, accounts):
    with SessionLocal.begin() as session:
        if session.connection().dialect.server_version_info[0] != 16:
            raise RuntimeError("Expected the local PostgreSQL 16 cluster.")
        for account in accounts:
            user = session.get(User, account["id"], with_for_update=True)
            if not (user and user.role == "user" and user.email == account["email"]
                    and re.fullmatch(r"phase2-[0-9a-f-]{36}@example\.invalid", user.email)):
                raise RuntimeError("Refusing to operate on an unverified account.")
            profiles = session.scalars(select(ExperimentProfile).where(
                ExperimentProfile.owner_id == user.id
            )).all()
            if action == "verify":
                assert {p.id for p in profiles} == set(account["ids"])
                for profile in profiles:
                    stored = profile.contact_phone_encrypted
                    if profile.id == account.get("phoneId"):
                        assert stored and stored != account["phone"].encode()
                        assert phone_cipher.decrypt(stored).decode() == account["phone"]
                    else:
                        assert stored is None
            elif action == "cleanup":
                for profile in profiles:
                    session.delete(profile)
                session.flush()
                session.delete(user)
            else:
                raise ValueError("Unknown test action")


if __name__ == "__main__":
    run(sys.argv[1], json.load(sys.stdin))
