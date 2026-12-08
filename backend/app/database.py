"""PostgreSQL connection and session setup."""

import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import DeclarativeBase, sessionmaker

load_dotenv(Path(__file__).resolve().parents[2] / ".env")
database_url = os.getenv("DATABASE_URL")
if not database_url:
    raise RuntimeError("Set DATABASE_URL in the project's .env file.")

url = make_url(database_url)
if url.drivername != "postgresql+psycopg2" or url.host != "127.0.0.1" or url.port != 5432:
    raise RuntimeError("DATABASE_URL must use postgresql+psycopg2 at 127.0.0.1:5432.")

engine = create_engine(url, pool_pre_ping=True, connect_args={"connect_timeout": 3})
SessionLocal = sessionmaker(bind=engine)


class Base(DeclarativeBase):
    pass


def database_reachable() -> bool:
    """Check whether PostgreSQL can execute a query now."""
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
    except SQLAlchemyError:
        return False
    return True


if __name__ == "__main__":
    reachable = database_reachable()
    print("PostgreSQL is reachable." if reachable else "PostgreSQL is unreachable.")
    raise SystemExit(0 if reachable else 1)
