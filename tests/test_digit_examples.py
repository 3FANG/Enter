import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from digit_examples import (
    exact_pixel_similarity,
    load_references,
    pixel_neighborhood,
    rank_references,
    save_example,
    tolerant_pixel_similarity,
)


class ExampleSavingTest(unittest.TestCase):
    def test_saves_evaluation_examples_separately_and_without_measurements(self):
        matrix = [[1]]
        measurements = {"filled_pixels": 1}
        with TemporaryDirectory() as directory:
            root = Path(directory)
            with patch("digit_examples.REFERENCE_DIR", root / "referrence"), patch(
                "digit_examples.EVAL_DIR", root / "evals"
            ):
                reference = save_example(matrix, 7, measurements)
                evaluation = save_example(matrix, 7)
                next_evaluation = save_example([[0]], 7)
                references, skipped = load_references(1)

            self.assertEqual(reference, root / "referrence/7/example_1.json")
            self.assertEqual(evaluation, root / "evals/7/example_1.json")
            self.assertEqual(next_evaluation, root / "evals/7/example_2.json")
            self.assertEqual(json.loads(reference.read_text()), {"matrix": matrix, "answer": 7, **measurements})
            self.assertEqual(json.loads(evaluation.read_text()), {"matrix": matrix, "answer": 7})
            self.assertEqual([path for path, _, _ in references], ["7/example_1.json"])
            self.assertEqual(skipped, 0)


class ReferenceRankingTest(unittest.TestCase):
    def test_ranks_valid_references_by_aligned_foreground_overlap(self):
        drawing = [[1, 0, 0], [1, 0, 0], [0, 0, 0]]
        shifted = [[0, 0, 0], [0, 0, 1], [0, 0, 1]]
        extra_stroke = [[0, 0, 0], [1, 0, 0], [1, 1, 0]]
        blank = [[0] * 3 for _ in range(3)]

        with TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "templates").mkdir()
            (root / "templates" / "exact.json").write_text(json.dumps({"matrix": shifted}))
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
        self.assertEqual(matches[0][:2], (100, "templates/exact.json"))
        self.assertAlmostEqual(matches[1][0], 200 / 3)
        self.assertEqual(matches[1][1], "stroke_00.json")
        self.assertEqual(matches[-1][1], "stroke_08.json")
        tolerant_matches = rank_references(drawing, references, with_tolerance=True)
        self.assertEqual(tolerant_matches[0][:2], (100, "templates/exact.json"))
        self.assertEqual(tolerant_matches[1][:2], (100, "stroke_00.json"))

    def test_tolerance_counts_diagonals_but_penalizes_distant_pixels(self):
        drawing = {(0, 0), (5, 5)}
        reference = {(0, 0), (1, 1), (2, 0)}

        self.assertEqual(exact_pixel_similarity(drawing, reference), 25)
        self.assertEqual(tolerant_pixel_similarity(drawing, reference, pixel_neighborhood(drawing)), 50)
