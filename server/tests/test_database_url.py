from app.database import _masked_url, _normalize_database_url

CLEAN = "postgresql://user:secret@host.example/db?sslmode=require"


def test_clean_url_is_unchanged():
    assert _normalize_database_url(CLEAN) == CLEAN
    assert _normalize_database_url(f"  {CLEAN}\n") == CLEAN


def test_leading_variable_name_is_removed():
    assert _normalize_database_url(f"DATABASE_URL={CLEAN}") == CLEAN
    assert _normalize_database_url(f"database_url={CLEAN}") == CLEAN


def test_surrounding_quotes_are_removed():
    assert _normalize_database_url(f'"{CLEAN}"') == CLEAN
    assert _normalize_database_url(f"'{CLEAN}'") == CLEAN


def test_line_wrapped_paste_is_joined():
    wrapped = "postgresql://user:secret@host.example/db?sslmode=require\n"
    assert _normalize_database_url(wrapped) == CLEAN
    assert _normalize_database_url(f"{CLEAN[:20]}\n{CLEAN[20:]}") == CLEAN


def test_masked_url_never_contains_the_password():
    masked = _masked_url(CLEAN)
    assert "secret" not in masked
    assert masked.startswith("postgresql://***@")
    assert "host.example" in masked
