from public_api.db.session import build_url, session_statements
from tests.conftest import make_settings


def test_session_is_read_only_with_timeout_and_schema() -> None:
    statements = session_statements(make_settings(db_statement_timeout_ms=1234))

    assert "SET default_transaction_read_only TO on" in statements
    assert "SET statement_timeout TO 1234" in statements
    assert "SET search_path TO cpat" in statements
    assert "SET application_name TO 'cpat-public-api'" in statements
    assert "SET DateStyle TO 'ISO, YMD'" in statements


def test_url_has_no_options() -> None:
    url = build_url(make_settings(db_target_session_attrs="read-write"))

    assert "options" not in url.query
    assert url.query == {"target_session_attrs": "read-write"}
    assert url.drivername == "postgresql+psycopg"


def test_url_without_target_session_attrs_has_empty_query() -> None:
    assert build_url(make_settings()).query == {}
