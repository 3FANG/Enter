import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from evaluate import evaluate


class EvaluationTest(unittest.TestCase):
    def test_reports_both_modes_and_rejects_mislabeled_example(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            reference = root / "referrence"
            tests = root / "evals"
            for folder, answer, rows in (
                (reference / "1", 1, (0, 3, 4, 5)),
                (reference / "2", 2, (4, 5)),
                (tests / "1", 1, (3, 4, 5)),
            ):
                folder.mkdir(parents=True)
                matrix = [[int(y in rows and x == 0) for x in range(28)] for y in range(28)]
                (folder / "example_1.json").write_text(json.dumps({"matrix": matrix, "answer": answer}))

            with patch("evaluate.REFERENCE_DIR", reference), patch("digit_examples.REFERENCE_DIR", reference), patch(
                "evaluate.EVAL_DIR", tests
            ):
                report = evaluate()
                self.assertEqual(report["exact"]["digits"]["1"]["answers"], {"example_1.json": 1})
                self.assertEqual(report["exact"]["summary"], {"correct": 1, "total": 1, "accuracy_percent": 100})
                self.assertEqual(report["with_tolerance"]["digits"]["1"]["answers"], {"example_1.json": 2})
                self.assertEqual(report["with_tolerance"]["summary"], {"correct": 0, "total": 1, "accuracy_percent": 0})

                (tests / "1").rename(tests / "2")
                with self.assertRaisesRegex(ValueError, r"evals/2/example_1\.json"):
                    evaluate()
