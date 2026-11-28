"""Test configuration.

A temporary SQLite database is forced for the whole test session so the tests can
never touch a real database from server/.env.
"""

import os
import pathlib
import tempfile

_TMP_DIR = pathlib.Path(tempfile.mkdtemp(prefix="backoffice-tests-"))
os.environ["DATABASE_URL"] = "sqlite:///" + (_TMP_DIR / "test.db").as_posix()
os.environ["CLIENT_URL"] = "http://localhost:5173"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402


@pytest.fixture(scope="session")
def client():
    """One client for the session; the lifespan seeds the demo data once."""
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture(scope="session")
def fiscal_year() -> int:
    return 2026
