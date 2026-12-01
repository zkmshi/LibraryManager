import csv
import json
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

import yaml

from src.librarymanager.database import database
from src.librarymanager.services import book_service, export_service


class ExportTestCase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self._old_db = database.DB_PATH
        self._old_out = export_service.OUT_DIR
        database.DB_PATH = Path(self._tmp.name) / "test_library.db"
        export_service.OUT_DIR = Path(self._tmp.name) / "out"
        database.init_db()

    def tearDown(self):
        database.DB_PATH = self._old_db
        export_service.OUT_DIR = self._old_out
        self._tmp.cleanup()

    def test_creates_out_folder_and_four_files(self):
        self.assertFalse(export_service.OUT_DIR.exists())
        files = export_service.export_table("reservations")
        self.assertEqual(
            sorted(f.name for f in files),
            ["data.csv", "data.json", "data.xml", "data.yaml"],
        )
        self.assertTrue(all(f.exists() for f in files))

    def test_reservations_have_nested_data(self):
        export_service.export_table("reservations")
        out = export_service.OUT_DIR

        data = json.loads((out / "data.json").read_text(encoding="utf-8"))
        self.assertEqual(len(data), 3)
        self.assertEqual(data[0]["status"]["name"], "Активна")
        self.assertEqual(data[0]["book"]["authors"][0]["last_name"], "Достоевский")
        self.assertIsNone(data[0]["librarian"])
        self.assertNotIn("password_hash", data[0]["reader"])

        self.assertEqual(yaml.safe_load((out / "data.yaml").read_text(encoding="utf-8")), data)

        root = ET.parse(out / "data.xml").getroot()
        self.assertEqual(root.tag, "reservations")
        self.assertEqual(len(root.findall("reservation")), 3)

        with open(out / "data.csv", encoding="utf-8-sig", newline="") as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 3)
        self.assertEqual(rows[0]["book_title"], "Преступление и наказание")

    def test_many_to_many_authors_joined_in_csv(self):
        book_service.create_book("Сборник", "000-0", [1, 2])
        export_service.export_table("books")
        out = export_service.OUT_DIR

        data = json.loads((out / "data.json").read_text(encoding="utf-8"))
        self.assertEqual(len(data[-1]["authors"]), 2)

        with open(out / "data.csv", encoding="utf-8-sig", newline="") as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(rows[-1]["authors_last_name"], "Толстой;Достоевский")

    def test_unknown_table_is_rejected(self):
        with self.assertRaises(ValueError):
            export_service.export_table("no_such_table")


if __name__ == "__main__":
    unittest.main()
