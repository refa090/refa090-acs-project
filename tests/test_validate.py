import copy
import unittest

from inboxsumm import db
from inboxsumm.extract import BadAnswer
from inboxsumm.pipeline import run
from inboxsumm.validate import check, dates_in, numbers_in

TEXT = """Test d.o.o.
DOBAVNICA št. D-77
Datum: 3. 12. 2026
Naročilo: N-5 z dne 1. 12. 2026
1 Vijak M8 2,5 kg 10,00 25,00
2 Matica 100 kos 1,20 120,00
Skupaj: 145,00 EUR"""
NOTE = {
    "stevilka": "D-77", "datum": "2026-12-03", "dobavitelj": "Test d.o.o.", "skupaj": 145.0,
    "postavke": [{"artikel": "Vijak M8", "kolicina": 2.5, "enota": "kg", "cena": 10.0},
                 {"artikel": "Matica", "kolicina": 100, "enota": "kos", "cena": 1.2}],
}


class ValidateTest(unittest.TestCase):
    def broken(self, **changes):
        return check({**copy.deepcopy(NOTE), **changes}, TEXT)

    def test_correct_note_passes(self):
        self.assertEqual(check(NOTE, TEXT), [])

    def test_missing_number(self):
        self.assertIn("manjka stevilka", self.broken(stevilka=None))

    def test_invented_supplier(self):
        self.assertIn("dobavitelj ni v besedilu", self.broken(dobavitelj="Drugo d.o.o."))

    def test_order_number_is_not_the_note_number(self):
        self.assertIn("stevilka je številka naročila", self.broken(stevilka="N-5"))

    def test_label_is_not_a_number(self):
        self.assertIn("stevilka nima nobene števke", self.broken(stevilka="DOBAVNICA št."))

    def test_order_heading_in_the_line_above_is_fine(self):
        text = TEXT.replace("št. D-77", "").replace("Datum: ", "Št. dokumenta   Datum naročila\nD-77   1. 12. 2026\nDatum: ")
        self.assertEqual(check(NOTE, text), [])

    def test_invented_date(self):
        self.assertIn("datum ni v besedilu", self.broken(datum="2026-03-12"))

    def test_skipped_row_breaks_the_total(self):
        self.assertIn("vsota postavk se ne ujema s skupnim zneskom",
                      self.broken(postavke=NOTE["postavke"][:1]))

    def test_decimal_comma_read_wrong(self):
        items = copy.deepcopy(NOTE["postavke"])
        items[0]["kolicina"] = 25.5
        self.assertIn("postavka 1: količina ni v besedilu", self.broken(postavke=items))

    def test_date_and_number_styles(self):
        self.assertEqual(dates_in("16. 10. 2026, 26.11.2026, 2026-11-18, 21 November 2026, 30. oktober 2026"),
                         {"2026-10-16", "2026-11-26", "2026-11-18", "2026-11-21", "2026-10-30"})
        self.assertTrue({1234.5, 2174.88} <= numbers_in("1.234,50 2,174.88"))


class PipelineTest(unittest.TestCase):
    """The pipeline around the model, with the model replaced by a stub."""

    def setUp(self):
        self.con = db.connect(":memory:")

    def tearDown(self):
        self.con.close()

    def test_bad_answer_goes_to_review_and_rerun_skips(self):
        def broken(text):
            raise BadAnswer("not json")
        first = list(run(self.con, "tests/samples", broken))
        self.assertEqual(len(first), 30)
        self.assertEqual({s for _, s, _ in first}, {"pregled"})
        second = list(run(self.con, "tests/samples", broken))
        self.assertEqual({s for _, s, _ in second}, {"preskočeno"})


if __name__ == "__main__":
    unittest.main()
