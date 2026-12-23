from collections.abc import Iterator
from functools import lru_cache

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from attendance.config import get_settings


class Base(DeclarativeBase):
    """Base class for ORM tables."""


@lru_cache
def get_session_factory() -> sessionmaker[Session]:
    url = get_settings().database_url.get_secret_value()
    return sessionmaker(create_engine(url, pool_pre_ping=True))


def get_session() -> Iterator[Session]:
    """Yield a session: commit on success, roll back on error."""
    with get_session_factory().begin() as session:
        yield session
