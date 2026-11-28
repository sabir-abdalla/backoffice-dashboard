import os

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

# Load variables from server/.env when present. Real environment variables win,
# which is what Render, Docker and CI rely on.
load_dotenv()

DATABASE_URL = (os.environ.get("DATABASE_URL") or "").strip()
if not DATABASE_URL:
    raise RuntimeError(
        "DATABASE_URL is not set. Copy server/.env.example to server/.env and fill "
        "in the connection string, or set DATABASE_URL in the environment."
    )

def _masked_url(url: str) -> str:
    """Same URL with any credentials replaced, safe to print in logs."""
    if "://" not in url:
        return url
    scheme, rest = url.split("://", 1)
    if "@" not in rest:
        return url
    return f"{scheme}://***@{rest.rsplit('@', 1)[1]}"


BASE_URL_MASKED = _masked_url(DATABASE_URL)

_IS_SQLITE = DATABASE_URL.startswith("sqlite")

_engine_kwargs: dict = {"pool_pre_ping": True}
if _IS_SQLITE:
    # SQLite is used for tests and for a zero-setup local run.
    _engine_kwargs["connect_args"] = {"check_same_thread": False}
    _engine_kwargs["pool_recycle"] = 1800
else:
    _engine_kwargs.update(
        pool_recycle=1800,
        pool_size=5,
        max_overflow=10,
    )

engine = create_engine(DATABASE_URL, **_engine_kwargs)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
