import copy
import unittest

from inboxsumm import db
from inboxsumm.extract import BadAnswer
from inboxsumm.layout import find_dates, numbers_in
from inboxsumm.pipeline import run
from inboxsumm.validate import check, review

TEXT = """Test d.o.o.
DOBAVNICA št. D-77
Datum: 3. 12. 2026
Naročilo: N-5 z dne 1. 12. 2026
Kupec: Naše podjetje d.o.o.
Z.    Artikel       Šifra     Količina    EM      Cena      Znesek
1     Vijak M8      4411      2,5         kg      10,00     25,00
2     Matica        4412      100         kos     1,20      120,00
                                          Skupaj: 145,00 EUR"""
NOTE = {
    "stevilka": "D-77", "datum": "2026-12-03", "dobavitelj": "Test d.o.o.", "skupaj": 145.0,
    "postavke": [{"artikel": "Vijak M8", "kolicina": 2.5, "enota": "kg", "cena": 10.0},
                 {"artikel": "Matica", "kolicina": 100, "enota": "kos", "cena": 1.2}],
}
COLUMNS = """Št. naročila      Datum naročila      Št. dobavnice      Datum dobave
60854             26. 10. 2026        35087              2. 11. 2026
"""


class ValidateTest(unittest.TestCase):
    def reasons(self, text=TEXT, **changes):
        return " | ".join(check({**copy.deepcopy(NOTE), **changes}, text, "Naše podjetje d.o.o."))

    def item(self, index, **changes):
        items = copy.deepcopy(NOTE["postavke"])
        items[index].update(changes)
        return items

    def test_correct_note_passes(self):
        self.assertEqual(self.reasons(), "")

    def test_number(self):
        self.assertIn("manjka stevilka", self.reasons(stevilka=None))
        self.assertIn("številka naročila", self.reasons(stevilka="N-5"))
        self.assertIn("nobene števke", self.reasons(stevilka="DOBAVNICA št."))
        self.assertIn("stevilka je datum", self.reasons(stevilka="3. 12. 2026"))
        self.assertIn("stevilka ni v besedilu", self.reasons(stevilka="D-7"))

    def test_date(self):
        self.assertIn("datum ni v besedilu", self.reasons(datum="2026-03-12"))
        self.assertIn("datum naročila", self.reasons(datum="2026-12-01"))

    def test_supplier(self):
        self.assertIn("dobavitelj ni v besedilu", self.reasons(dobavitelj="Drugo d.o.o."))
        self.assertIn("naše podjetje", self.reasons(dobavitelj="Naše podjetje d.o.o."))
        self.assertIn("samo napis", self.reasons(dobavitelj="Kupec"))
        text = TEXT + "\nIzdajatelj / Issuer:\nTest d.o.o., Pot 3, 3000 Celje"
        self.assertIn("samo napis", self.reasons(text, dobavitelj="Izdajatelj / Issuer:"))
        self.assertIn("tudi naslov", self.reasons(text, dobavitelj="Test d.o.o., Pot 3, 3000 Celje"))

    def test_heading_above_the_value(self):
        text = COLUMNS + TEXT.replace("št. D-77", "").replace("Datum: 3. 12. 2026", "")
        self.assertEqual(self.reasons(text, stevilka="35087", datum="2026-11-02"), "")
        self.assertIn("številka naročila", self.reasons(text, stevilka="60854", datum="2026-11-02"))
        self.assertIn("datum naročila", self.reasons(text, stevilka="35087", datum="2026-10-26"))

    def test_value_from_the_wrong_column(self):
        self.assertIn("postavka 1: količina ni v svojem stolpcu", self.reasons(postavke=self.item(0, kolicina=4411)))
        self.assertIn("postavka 2: cena ni v svojem stolpcu", self.reasons(postavke=self.item(1, cena=100)))
        self.assertIn("količina ni v svojem stolpcu", self.reasons(postavke=self.item(0, kolicina=25)))

    def test_skipped_row(self):
        self.assertIn("izpuščene vrstice tabele: 1", self.reasons(postavke=NOTE["postavke"][:1]))

    def test_wrong_printed_total(self):
        self.assertIn("vsota postavk", self.reasons(TEXT.replace("145,00", "155,00"), skupaj=155.0))

    def test_unknown_table_goes_to_review(self):
        self.assertIn("stolpec količine ni prepoznan", self.reasons(TEXT.replace("Količina", "Xxxxxxxx")))

    def test_rejected_value_is_removed_not_replaced(self):
        bad = {**copy.deepcopy(NOTE), "datum": "2026-12-01", "postavke": self.item(0, kolicina=4411)}
        clean, reasons = review(bad, TEXT)
        self.assertIsNone(clean["datum"])
        self.assertIsNone(clean["postavke"][0]["kolicina"])
        self.assertEqual(clean["postavke"][1], NOTE["postavke"][1])
        self.assertIn("(model: 2026-12-01)", " ".join(reasons))
        self.assertEqual(bad["datum"], "2026-12-01")

    def test_date_and_number_styles(self):
        line = "16. 10. 2026, 26.11.2026, 2026-11-18, 21 November 2026, 30. oktober 2026, 31. 2. 2026"
        self.assertEqual([d for d, _ in find_dates(line)],
                         ["2026-10-16", "2026-11-26", "2026-11-18", "2026-11-21", "2026-10-30"])
        self.assertTrue({1234.5, 2174.88} <= numbers_in("1.234,50 2,174.88"))
        self.assertEqual(numbers_in("2,5"), {2.5})


class PipelineTest(unittest.TestCase):
    """The pipeline around the model, with the model replaced by a stub."""

    def setUp(self):
        self.con = db.connect(":memory:")

    def tearDown(self):
        self.con.close()

    def test_bad_answer_goes_to_review_and_rerun_skips(self):
        def broken(text, company):
            raise BadAnswer("not json")
        first = list(run(self.con, "tests/samples", extract_fn=broken))
        self.assertEqual(len(first), 30)
        self.assertEqual({s for _, s, _ in first}, {"pregled"})
        second = list(run(self.con, "tests/samples", extract_fn=broken))
        self.assertEqual({s for _, s, _ in second}, {"preskočeno"})


class CorrectAnswersTest(unittest.TestCase):
    """The checks must agree with the correct values of every generated note."""

    def test_truth_is_accepted_or_sent_to_review_as_expected(self):
        import json
        from pathlib import Path
        from inboxsumm.mail import pdf_attachments
        from inboxsumm.pdftext import extract_text
        for folder in ("tests/samples", "tests/samples_hard"):
            truth = json.loads(Path(folder, "truth.json").read_text(encoding="utf-8"))
            for source, pdf in pdf_attachments(folder):
                t = truth[source]
                if not t["ima_besedilo"] or t.get("napaka") == "skupaj":
                    continue
                with self.subTest(source):
                    reasons = check(t, extract_text(pdf), "Kupec Primer d.o.o.")
                    self.assertEqual("pregled" if reasons else "ok", t["pricakovan_status"], reasons)


if __name__ == "__main__":
    unittest.main()
