from collections.abc import Generator
from pathlib import Path

from sqlalchemy import Engine, URL, create_engine, inspect
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker


DATABASE_PATH = Path(__file__).resolve().parent.parent / "devtrack.db"
DATABASE_URL = URL.create(
    drivername="sqlite",
    database=str(DATABASE_PATH),
)

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False},
)
SessionLocal = sessionmaker(
    bind=engine,
    autocommit=False,
    autoflush=False,
)


class Base(DeclarativeBase):
    """Base class for future SQLAlchemy models."""


def migrate_project_due_date(database_engine: Engine) -> None:
    """Add the optional project due date column to an existing SQLite table."""
    project_columns = {
        column["name"] for column in inspect(database_engine).get_columns("projects")
    }
    if "due_date" in project_columns:
        return

    with database_engine.begin() as connection:
        connection.exec_driver_sql(
            "ALTER TABLE projects ADD COLUMN due_date DATE NULL"
        )


def get_db() -> Generator[Session, None, None]:
    """Provide one database session and close it after the request."""
    database = SessionLocal()
    try:
        yield database
    finally:
        database.close()
