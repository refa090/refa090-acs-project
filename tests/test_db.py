import sqlite3
import unittest

from inboxsumm import db

NOTE = {
    "stevilka": "D-1", "datum": "2026-12-01", "dobavitelj": "Test d.o.o.",
    "postavke": [{"artikel": "Vijak", "kolicina": 2.5, "enota": "kg", "cena": None}],
}


class DbTest(unittest.TestCase):
    def setUp(self):
        self.con = db.connect(":memory:")

    def tearDown(self):
        self.con.close()

    def test_note_and_items_are_linked(self):
        self.assertEqual(db.save(self.con, NOTE, "a.eml/a.pdf", []), "ok")
        row = self.con.execute(
            "SELECT d.stevilka, p.artikel, p.kolicina, p.cena FROM postavke p"
            " JOIN dobavnice d ON d.id = p.dobavnica_id").fetchone()
        self.assertEqual(tuple(row), ("D-1", "Vijak", 2.5, None))

    def test_reasons_mean_review(self):
        self.assertEqual(db.save(self.con, NOTE, "a", ["manjka datum"]), "pregled")
        self.assertFalse(db.note_exists(self.con, "Test d.o.o.", "D-1"))

    def test_failed_save_leaves_nothing(self):
        bad = dict(NOTE, postavke=[{"artikel": "x", "kolicina": object()}])
        with self.assertRaises(sqlite3.Error):
            db.save(self.con, bad, "a", [])
        self.assertEqual(self.con.execute("SELECT count(*) FROM dobavnice").fetchone()[0], 0)


if __name__ == "__main__":
    unittest.main()
