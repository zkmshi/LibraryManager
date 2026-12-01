import tempfile
import unittest
from pathlib import Path

from src.librarymanager.database import database
from src.librarymanager.repositories import reservation_status_repository
from src.librarymanager.services import auth_service, book_service, reservation_service
from src.librarymanager.services.sorting import SORT_BY_ALPHABET


class DatabaseTestCase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self._old_path = database.DB_PATH
        database.DB_PATH = Path(self._tmp.name) / "test_library.db"
        database.init_db()

    def tearDown(self):
        database.DB_PATH = self._old_path
        self._tmp.cleanup()

    def test_tables_are_filled(self):
        conn = database.get_connection()
        for table in ("roles", "reservation_statuses", "users",
                      "authors", "books", "book_authors", "reservations"):
            count = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
            self.assertGreater(count, 0, table)
        self.assertEqual(conn.execute("PRAGMA foreign_key_check").fetchall(), [])
        conn.close()

    def test_default_users_can_log_in(self):
        self.assertEqual(auth_service.authenticate("admin", "admin").role_id, 2)
        self.assertEqual(auth_service.authenticate("reader", "reader").role_id, 1)
        self.assertIsNone(auth_service.authenticate("admin", "wrong"))

    def test_reference_data_is_in_russian(self):
        self.assertEqual(
            [s.name for s in reservation_status_repository.get_all()],
            ["Активна", "Возвращена", "Отменена"],
        )
        self.assertEqual(reservation_service.get_status_name(1), "Активна")

    def test_lists_sorted_by_id_and_by_alphabet(self):
        by_id = [b.book_id for b in book_service.get_all_books()]
        self.assertEqual(by_id, sorted(by_id))

        titles = [b.title for b in book_service.get_all_books(SORT_BY_ALPHABET)]
        self.assertEqual(titles, sorted(titles, key=str.casefold))

    def test_free_books_exclude_reserved(self):
        free_ids = [b.book_id for b in book_service.get_free_books()]
        self.assertNotIn(3, free_ids)
        self.assertIn(1, free_ids)

    def test_reservation_flow(self):
        reader = auth_service.authenticate("reader", "reader")
        admin = auth_service.authenticate("admin", "admin")

        reservation_service.create_reservation(reader.user_id, 4)
        self.assertFalse(book_service.is_book_available(4))
        with self.assertRaises(ValueError):
            reservation_service.create_reservation(reader.user_id, 4)

        active = [r for r in reservation_service.get_all_reservations()
                  if r.book_id == 4][0]
        reservation_service.return_book(active.reservation_id, admin.user_id)
        self.assertTrue(book_service.is_book_available(4))


if __name__ == "__main__":
    unittest.main()
