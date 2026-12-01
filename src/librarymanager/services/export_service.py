import csv
import json
import xml.etree.ElementTree as ET
from pathlib import Path

import yaml

from src.librarymanager.database.database import PROJECT_ROOT
from src.librarymanager.repositories import export_repository as repo

OUT_DIR = PROJECT_ROOT / "out"
DEFAULT_TABLE = "reservations"
MAX_DEPTH = 2
HIDDEN_COLUMNS = {"password_hash"}

TABLE_TITLES = {
    "roles": "Роли",
    "reservation_statuses": "Статусы бронирования",
    "users": "Пользователи",
    "authors": "Авторы",
    "books": "Произведения",
    "book_authors": "Связь авторов и произведений",
    "reservations": "Бронирования",
}


def get_exportable_tables() -> list[str]:
    return repo.get_table_names()


def get_table_title(table: str) -> str:
    return TABLE_TITLES.get(table, table)


def _relation_name(column: str, ref_table: str) -> str:
    return column[:-3] if column.endswith("_id") else ref_table


def _singular(name: str) -> str:
    if name.endswith("ies"):
        return name[:-3] + "y"
    if name.endswith("ses"):
        return name[:-2]
    if name.endswith("s"):
        return name[:-1]
    return name + "_item"


def _find_link_tables(table: str) -> list[tuple[str, str, str, str]]:
    result = []

    for link_table in repo.get_table_names():
        foreign_keys = repo.get_foreign_keys(link_table)
        own = [col for col, (ref, _) in foreign_keys.items() if ref == table]
        other_columns = set(repo.get_columns(link_table)) - {repo.get_primary_key(link_table)}

        if len(own) != 1 or other_columns != set(foreign_keys) or len(foreign_keys) < 2:
            continue

        for col, (ref_table, ref_col) in foreign_keys.items():
            if col != own[0]:
                result.append((link_table, own[0], col, ref_table, ref_col))

    return result


def _expand_row(table: str, row: dict, depth: int, skip_link: str | None = None) -> dict:
    foreign_keys = repo.get_foreign_keys(table)
    result = {}

    for column, value in row.items():
        if column in HIDDEN_COLUMNS:
            continue

        if column in foreign_keys and depth < MAX_DEPTH:
            ref_table, ref_column = foreign_keys[column]
            name = _relation_name(column, ref_table)
            related = repo.get_row_by_value(ref_table, ref_column, value)
            result[name] = _expand_row(ref_table, related, depth + 1) if related else None
        else:
            result[column] = value

    if depth < MAX_DEPTH:
        pk_value = row[repo.get_primary_key(table)]

        for link_table, own_col, other_col, ref_table, ref_col in _find_link_tables(table):
            if link_table == skip_link:
                continue
            items = repo.get_linked_rows(ref_table, ref_col, link_table, other_col, own_col, pk_value)
            result[ref_table] = [_expand_row(ref_table, item, depth + 1, link_table) for item in items]

    return result


def build_data(table: str) -> list[dict]:
    return [_expand_row(table, row, 0) for row in repo.get_all_rows(table)]


def _flatten(data: dict, prefix: str = "") -> dict:
    flat = {}

    for key, value in data.items():
        name = f"{prefix}_{key}" if prefix else key

        if isinstance(value, dict):
            flat.update(_flatten(value, name))
        elif isinstance(value, list):
            items = [_flatten(v) if isinstance(v, dict) else {"": v} for v in value]
            keys = list(dict.fromkeys(k for item in items for k in item))
            for k in keys:
                column = f"{name}_{k}" if k else name
                flat[column] = ";".join(str(item.get(k, "")) for item in items)
        else:
            flat[name] = "" if value is None else value

    return flat


def _csv_columns(rows: list[dict]) -> list[str]:
    columns = []

    for row in rows:
        previous = None
        for key in row:
            if key not in columns:
                position = columns.index(previous) + 1 if previous else 0
                columns.insert(position, key)
            previous = key

    return [
        c for c in columns
        if not (any(other.startswith(c + "_") for other in columns)
                and all(row.get(c, "") == "" for row in rows))
    ]


def _to_xml_element(tag: str, value) -> ET.Element:
    element = ET.Element(tag)

    if isinstance(value, dict):
        for key, item in value.items():
            element.append(_to_xml_element(key, item))
    elif isinstance(value, list):
        for item in value:
            element.append(_to_xml_element(_singular(tag), item))
    elif value is not None:
        element.text = str(value)

    return element


def _write_json(data, path: Path):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def _write_csv(data, path: Path):
    rows = [_flatten(item) for item in data]
    columns = _csv_columns(rows)

    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=columns, extrasaction="ignore", restval="")
        writer.writeheader()
        writer.writerows(rows)


def _write_xml(table: str, data, path: Path):
    root = _to_xml_element(table, data)
    ET.indent(root, space="  ")
    ET.ElementTree(root).write(path, encoding="utf-8", xml_declaration=True)


def _write_yaml(data, path: Path):
    with open(path, "w", encoding="utf-8") as f:
        yaml.safe_dump(data, f, allow_unicode=True, sort_keys=False)


def export_table(table: str = DEFAULT_TABLE) -> list[Path]:
    data = build_data(table)

    OUT_DIR.mkdir(exist_ok=True)

    json_path = OUT_DIR / "data.json"
    csv_path = OUT_DIR / "data.csv"
    xml_path = OUT_DIR / "data.xml"
    yaml_path = OUT_DIR / "data.yaml"

    _write_json(data, json_path)
    _write_csv(data, csv_path)
    _write_xml(table, data, xml_path)
    _write_yaml(data, yaml_path)

    return [json_path, csv_path, xml_path, yaml_path]
