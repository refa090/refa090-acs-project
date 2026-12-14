import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from inboxsumm import choice


class ChoiceTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.file = Path(tmp.name) / "data" / "model.txt"
        p = patch.object(choice, "installed_models", return_value=set(choice.MODELS.values()))
        p.start()
        self.addCleanup(p.stop)

    def test_default_until_something_is_picked(self):
        self.assertEqual(choice.current(self.file), "qwen3:8b-q4_K_M")

    def test_pick_is_remembered(self):
        choice.pick("27B", self.file)
        self.assertEqual(choice.current(self.file), "qwen3.8:27b-mtp-q4_K_M")
        choice.pick("8b", self.file)
        self.assertEqual(choice.current(self.file), "qwen3:8b-q4_K_M")

    def test_missing_model_is_refused_and_choice_stays(self):
        choice.pick("27b", self.file)
        with self.assertRaises(ValueError):
            choice.pick("72b", self.file)
        self.assertEqual(choice.current(self.file), "qwen3.8:27b-mtp-q4_K_M")


if __name__ == "__main__":
    unittest.main()
