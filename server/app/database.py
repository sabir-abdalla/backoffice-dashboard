import os

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

# Load variables from server/.env when present. Real environment variables win,
# which is what Render, Docker and CI rely on.
load_dotenv()


def _normalize_database_url(raw: str) -> str:
    """Tolerate common copy/paste artefacts in the connection string.

    Dashboards often receive values wrapped in quotes, prefixed with the
    variable name (``DATABASE_URL=postgresql://...``) or line-wrapped, all of
    which make SQLAlchemy reject the URL even though the credentials are fine.
    """
    value = (raw or "").strip()
    if value.lower().startswith("database_url="):
        value = value.split("=", 1)[1].strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
        value = value[1:-1].strip()
    # A URL never contains raw whitespace, so remove line breaks and spaces.
    return "".join(value.split())


def _masked_url(url: str) -> str:
    """Same URL with any credentials replaced, safe to print in logs."""
    if "://" not in url:
        return url
    scheme, rest = url.split("://", 1)
    if "@" not in rest:
        return url
    return f"{scheme}://***@{rest.rsplit('@', 1)[1]}"


DATABASE_URL = _normalize_database_url(os.environ.get("DATABASE_URL") or "")
if not DATABASE_URL:
    raise RuntimeError(
        "DATABASE_URL is not set. Copy server/.env.example to server/.env and fill "
        "in the connection string, or set DATABASE_URL in the environment."
    )

if not DATABASE_URL.startswith(("postgresql://", "postgres://", "sqlite://")):
    raise RuntimeError(
        "DATABASE_URL is malformed: expected a single-line value starting with "
        "'postgresql://' (Neon/Postgres) or 'sqlite://'. Paste only the URL, without "
        "'DATABASE_URL=', surrounding quotes or line breaks, and make sure it is in "
        "the DATABASE_URL field rather than CLIENT_URL."
    )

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

try:
    engine = create_engine(DATABASE_URL, **_engine_kwargs)
except Exception as exc:  # pragma: no cover - defensive, checked above
    raise RuntimeError(
        "SQLAlchemy could not parse DATABASE_URL. It must be the Neon connection "
        "string in the form postgresql://user:password@host/database?sslmode=require "
        "with no extra text around it."
    ) from exc

SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
