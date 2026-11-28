import hashlib
import logging
import os
import re

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

# Load variables from server/.env when present. Real environment variables win,
# which is what Render, Docker and CI rely on.
load_dotenv()

logger = logging.getLogger("uvicorn.error")

_URL_PATTERN = re.compile(
    r"(?:postgres(?:ql)?://|sqlite://)[^\s\"'<>]+", re.IGNORECASE
)
_VARIABLE_PATTERN = re.compile(r"\b[A-Z_][A-Z0-9_]{2,}\s*=")
_DATABASE_URL_PREFIX = re.compile(r"(?i)^database_url\s*=")


def _normalize_database_url(raw: str) -> str:
    """Extract a usable connection string from a possibly messy value.

    Dashboard fields regularly receive the whole ``.env`` line, a quoted value,
    a value with spaces around ``=`` or a line-wrapped URL. All of those are
    recoverable, so instead of failing we pull the first URL-looking token out
    of whatever was pasted.
    """
    value = (raw or "").strip().lstrip("\ufeff")

    # Drop matching surrounding quotes.
    if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
        value = value[1:-1].strip()
        value = value.lstrip("\ufeff")

    # Drop a leading "DATABASE_URL=" (with or without spaces).
    if _DATABASE_URL_PREFIX.match(value):
        value = value.split("=", 1)[1].strip()

    # A URL-only value may be line-wrapped: rejoin it. If another
    # VARIABLE= line was pasted too, leave it alone so the URL match stops there.
    if not _VARIABLE_PATTERN.search(value):
        value = "".join(value.split())

    match = _URL_PATTERN.search(value)
    if match:
        return match.group(0)
    return value


def _fingerprint(value: str) -> str:
    """Short, non-reversible identifier so a value can be compared in logs."""
    return hashlib.sha256(value.encode("utf-8")).hexdigest()[:10]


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
        "DATABASE_URL does not contain a Postgres connection string "
        f"(value length {len(DATABASE_URL)}, fingerprint {_fingerprint(DATABASE_URL)}). "
        "It must be the Neon connection string, for example "
        "postgresql://user:password@host/database?sslmode=require. "
        "Replace the whole value with the URL copied from server/.env."
    )

BASE_URL_MASKED = _masked_url(DATABASE_URL)
logger.info(
    "Database target: %s (value fingerprint %s)",
    BASE_URL_MASKED,
    _fingerprint(DATABASE_URL),
)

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
