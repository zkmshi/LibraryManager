import sqlite3

from src.librarymanager.database.database import get_connection


def get_table_names() -> list[str]:
    conn = get_connection()
    rows = conn.execute(
        """
        SELECT name FROM sqlite_master
        WHERE type = 'table' AND name NOT LIKE 'sqlite_%'
        ORDER BY rowid
        """
    ).fetchall()
    conn.close()
    return [row[0] for row in rows]


def _check_table(table: str) -> None:
    if table not in get_table_names():
        raise ValueError(f"Таблица «{table}» не найдена")


def get_primary_key(table: str) -> str:
    _check_table(table)
    conn = get_connection()
    rows = conn.execute(f'PRAGMA table_info("{table}")').fetchall()
    conn.close()
    return next(row[1] for row in rows if row[5] == 1)


def get_columns(table: str) -> list[str]:
    _check_table(table)
    conn = get_connection()
    rows = conn.execute(f'PRAGMA table_info("{table}")').fetchall()
    conn.close()
    return [row[1] for row in rows]


def get_foreign_keys(table: str) -> dict[str, tuple[str, str]]:
    _check_table(table)
    conn = get_connection()
    rows = conn.execute(f'PRAGMA foreign_key_list("{table}")').fetchall()
    conn.close()
    return {row[3]: (row[2], row[4]) for row in rows}


def get_all_rows(table: str) -> list[dict]:
    _check_table(table)
    pk = get_primary_key(table)
    conn = get_connection()
    conn.row_factory = sqlite3.Row
    rows = conn.execute(f'SELECT * FROM "{table}" ORDER BY "{pk}"').fetchall()
    conn.close()
    return [dict(row) for row in rows]


def get_row_by_value(table: str, column: str, value) -> dict | None:
    _check_table(table)
    conn = get_connection()
    conn.row_factory = sqlite3.Row
    row = conn.execute(
        f'SELECT * FROM "{table}" WHERE "{column}" = ?', (value,)
    ).fetchone()
    conn.close()
    return dict(row) if row else None


def get_linked_rows(table: str, table_column: str, link_table: str,
                    link_other_column: str, link_own_column: str,
                    own_value) -> list[dict]:
    _check_table(table)
    _check_table(link_table)
    link_pk = get_primary_key(link_table)
    conn = get_connection()
    conn.row_factory = sqlite3.Row
    rows = conn.execute(
        f"""
        SELECT t.* FROM "{table}" t
        JOIN "{link_table}" l ON l."{link_other_column}" = t."{table_column}"
        WHERE l."{link_own_column}" = ?
        ORDER BY l."{link_pk}"
        """,
        (own_value,),
    ).fetchall()
    conn.close()
    return [dict(row) for row in rows]
