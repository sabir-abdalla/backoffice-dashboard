from app.database import _fingerprint, _masked_url, _normalize_database_url

CLEAN = "postgresql://user:secret@host.example/db?sslmode=require"


def test_clean_url_is_unchanged():
    assert _normalize_database_url(CLEAN) == CLEAN
    assert _normalize_database_url(f"  {CLEAN}\n") == CLEAN


def test_leading_variable_name_is_removed():
    assert _normalize_database_url(f"DATABASE_URL={CLEAN}") == CLEAN
    assert _normalize_database_url(f"database_url={CLEAN}") == CLEAN
    assert _normalize_database_url(f"DATABASE_URL = {CLEAN}") == CLEAN


def test_surrounding_quotes_are_removed():
    assert _normalize_database_url(f'"{CLEAN}"') == CLEAN
    assert _normalize_database_url(f"'{CLEAN}'") == CLEAN
    assert _normalize_database_url(f'"DATABASE_URL={CLEAN}"') == CLEAN
    # Only a leading quote: the URL is still recoverable.
    assert _normalize_database_url(f'"{CLEAN}') == CLEAN


def test_bom_and_stray_whitespace_are_ignored():
    assert _normalize_database_url("\ufeff" + CLEAN) == CLEAN
    assert _normalize_database_url("\n\t" + CLEAN + "\r\n") == CLEAN


def test_line_wrapped_url_is_rejoined():
    wrapped = f"{CLEAN[:24]}\n{CLEAN[24:]}"
    assert _normalize_database_url(wrapped) == CLEAN


def test_whole_env_block_yields_only_the_url():
    text = f"DATABASE_URL={CLEAN}\nCLIENT_URL=http://localhost:5173\n"
    assert _normalize_database_url(text) == CLEAN


def test_value_without_a_url_is_returned_for_the_error_message():
    assert _normalize_database_url("Enter value") == "Entervalue"
    assert _normalize_database_url("http://localhost:5173") == "http://localhost:5173"


def test_fingerprint_is_stable_and_short():
    assert _fingerprint(CLEAN) == _fingerprint(CLEAN)
    assert len(_fingerprint(CLEAN)) == 10
    assert _fingerprint(CLEAN) != _fingerprint(CLEAN + "x")


def test_masked_url_never_contains_the_password():
    masked = _masked_url(CLEAN)
    assert "secret" not in masked
    assert masked.startswith("postgresql://***@")
    assert "host.example" in masked
