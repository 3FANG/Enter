import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from digit_examples import load_references, rank_references


class ReferenceRankingTest(unittest.TestCase):
    def test_ranks_valid_references_by_aligned_foreground_overlap(self):
        drawing = [[1, 0, 0], [1, 0, 0], [0, 0, 0]]
        shifted = [[0, 0, 0], [0, 0, 1], [0, 0, 1]]
        extra_stroke = [[0, 0, 0], [1, 0, 0], [1, 1, 0]]
        blank = [[0] * 3 for _ in range(3)]

        with TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "1").mkdir()
            (root / "1" / "exact.json").write_text(json.dumps({"matrix": shifted}))
            for index in range(12):
                (root / f"stroke_{index:02}.json").write_text(json.dumps({"matrix": extra_stroke}))
            (root / "invalid.json").write_text("{")
            (root / "blank.json").write_text(json.dumps({"matrix": blank}))

            with patch("digit_examples.REFERENCE_DIR", root):
                references, skipped = load_references(3)

        self.assertEqual(len(references), 13)
        self.assertEqual(skipped, 2)
        self.assertIsNone(rank_references(blank, references))
        matches = rank_references(drawing, references)
        self.assertEqual(len(matches), 10)
        self.assertEqual(matches[0][:2], (100, "1/exact.json"))
        self.assertAlmostEqual(matches[1][0], 200 / 3)
        self.assertEqual(matches[1][1], "stroke_00.json")
        self.assertEqual(matches[-1][1], "stroke_08.json")
