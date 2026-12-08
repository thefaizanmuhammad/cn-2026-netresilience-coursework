"""Database tables for users and saved experiment profiles."""

from sqlalchemy import CheckConstraint, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from .database import Base, engine


class User(Base):
    __tablename__ = "users"
    __table_args__ = (CheckConstraint("role IN ('user', 'admin')", name="valid_role"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(254), unique=True)
    password_hash: Mapped[str] = mapped_column(String(60))
    role: Mapped[str] = mapped_column(String(5), server_default="user")


class ExperimentProfile(Base):
    __tablename__ = "experiment_profiles"
    __table_args__ = (
        CheckConstraint("protocol IN ('tcp', 'udp')", name="valid_protocol"),
        CheckConstraint("latency_ms >= 0", name="nonnegative_latency"),
        CheckConstraint("packet_loss_pct BETWEEN 0 AND 100", name="valid_packet_loss"),
        CheckConstraint("bandwidth_kbps > 0", name="positive_bandwidth"),
        CheckConstraint("duration_seconds > 0", name="positive_duration"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    name: Mapped[str] = mapped_column(String(100))
    protocol: Mapped[str] = mapped_column(String(3))
    latency_ms: Mapped[int]
    packet_loss_pct: Mapped[float]
    bandwidth_kbps: Mapped[int | None]
    duration_seconds: Mapped[int]
    contact_phone_encrypted: Mapped[bytes | None]


def create_tables() -> None:
    Base.metadata.create_all(engine)


if __name__ == "__main__":
    create_tables()
    print("Database tables are ready.")
