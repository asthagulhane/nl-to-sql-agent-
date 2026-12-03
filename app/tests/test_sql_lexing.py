"""Regression tests for SQL lexical validation.

The validator must distinguish SQL syntax from text inside literals/comments;
SQLite's authorizer remains the authoritative execution-time policy.
"""

from app.llm_service import execute_query, validate_sql_candidate


def test_keywords_and_semicolons_inside_string_literals_are_allowed(tmp_path):
    db_path = tmp_path / "literal_test.db"
    result = execute_query(
        "SELECT 'DELETE; UPDATE; DROP' AS customer_note",
        db_path=str(_create_database(db_path)),
        role="viewer",
    )

    assert result["success"] is True
    assert result["results"][0]["customer_note"] == "DELETE; UPDATE; DROP"


def test_semicolon_inside_quoted_identifier_is_not_a_statement_separator():
    valid, reason = validate_sql_candidate(
        'SELECT "metric;name" FROM metrics'
    )

    assert valid is True
    assert reason == ""


def test_semicolon_inside_sql_comment_is_not_a_statement_separator():
    valid, reason = validate_sql_candidate(
        "SELECT 1 /* ; DELETE FROM users */"
    )

    assert valid is True
    assert reason == ""


def test_multiple_statements_with_whitespace_are_rejected():
    valid, reason = validate_sql_candidate(
        "SELECT 1;  SELECT 2"
    )

    assert valid is False
    assert "Multiple SQL statements" in reason


def test_multiple_statements_after_comment_are_rejected():
    valid, reason = validate_sql_candidate(
        "SELECT 1 /* harmless */; DELETE FROM users"
    )

    assert valid is False
    assert "Multiple SQL statements" in reason


def test_backslash_does_not_escape_sqlite_string_delimiter():
    valid, reason = validate_sql_candidate(
        "SELECT 'value\\\\'; DELETE FROM customers"
    )

    assert valid is False
    assert "Multiple SQL statements" in reason


def _create_database(path):
    import sqlite3

    connection = sqlite3.connect(path)
    connection.execute("CREATE TABLE marker (id INTEGER PRIMARY KEY)")
    connection.commit()
    connection.close()
    return path
