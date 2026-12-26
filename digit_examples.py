import json
import re
from pathlib import Path
from tempfile import TemporaryDirectory


REFERENCE_DIR = Path(__file__).resolve().parent / "referrence"
EVAL_DIR = REFERENCE_DIR.with_name("evals")
CANVAS_SIZE = 28


def load_example_matrix(path, canvas_size):
    return load_example(path, canvas_size)["matrix"]


def load_example(path, canvas_size):
    example = json.loads(Path(path).expanduser().read_text(encoding="utf-8"))
    matrix = example.get("matrix") if isinstance(example, dict) else None
    if not isinstance(matrix, list) or len(matrix) != canvas_size:
        raise ValueError(f"В JSON нужна матрица {canvas_size} × {canvas_size}.")
    for row in matrix:
        if not isinstance(row, list) or len(row) != canvas_size:
            raise ValueError(f"В JSON нужна матрица {canvas_size} × {canvas_size}.")
        if any(type(pixel) is not int or pixel not in (0, 1) for pixel in row):
            raise ValueError("Пиксели матрицы должны быть целыми числами 0 или 1.")
    return example


def measure_canvas(matrix):
    filled_pixel_columns = []
    for row in matrix:
        for column, pixel in enumerate(row):
            if pixel == 1:
                filled_pixel_columns.append(column)

    total_filled_pixels = len(filled_pixel_columns)
    print(f"filled_pixel_columns={filled_pixel_columns}")
    if total_filled_pixels == 0:
        return None

    leftmost_column = min(filled_pixel_columns)
    rightmost_column = max(filled_pixel_columns)
    center_column = (leftmost_column + rightmost_column) // 2

    first_center_column = max(0, center_column - 2)
    last_center_column = min(len(matrix[0]) - 1, center_column + 2)
    center_columns = range(first_center_column, last_center_column + 1)

    center_filled_pixels = 0
    for column in filled_pixel_columns:
        if column in center_columns:
            center_filled_pixels += 1

    return {
        "filled_pixels": total_filled_pixels,
        "center_filled_pixels": center_filled_pixels,
        "center_filled_ratio": center_filled_pixels / total_filled_pixels,
        "center_region": list(center_columns),
    }


def alignment_anchor(matrix):
    filled_columns = []
    bottom_row = None
    for row_index, row in enumerate(matrix):
        for column, pixel in enumerate(row):
            if pixel == 1:
                filled_columns.append(column)
                bottom_row = row_index

    if bottom_row is None:
        return None

    center_column = (min(filled_columns) + max(filled_columns)) // 2
    return center_column, bottom_row


def alignment_offset(drawing, reference):
    drawing_anchor = alignment_anchor(drawing)
    reference_anchor = alignment_anchor(reference)
    if drawing_anchor is not None and reference_anchor is not None:
        return drawing_anchor[0] - reference_anchor[0], drawing_anchor[1] - reference_anchor[1]


def filled_pixels(matrix, offset=(0, 0)):
    offset_x, offset_y = offset
    return {
        (column + offset_x, row_index + offset_y)
        for row_index, row in enumerate(matrix)
        for column, pixel in enumerate(row)
        if pixel == 1
    }


def _aligned_pixels(matrix):
    anchor = alignment_anchor(matrix)
    if anchor is None:
        return set()
    center, bottom = anchor
    return filled_pixels(matrix, (-center, -bottom))


def pixel_neighborhood(pixels):
    return {
        (x + dx, y + dy)
        for x, y in pixels
        for dx in (-1, 0, 1)
        for dy in (-1, 0, 1)
    }


def exact_pixel_similarity(drawing_pixels, reference_pixels):
    """Сравнивает множества координат закрашенных пикселей."""
    matching_pixel_count = len(drawing_pixels & reference_pixels)
    total_filled_pixel_count = len(drawing_pixels | reference_pixels)
    if total_filled_pixel_count == 0:
        return 100
    return 100 * matching_pixel_count / total_filled_pixel_count


def tolerant_pixel_similarity(drawing_pixels, reference_pixels, drawing_neighborhood):
    """drawing_neighborhood включает пиксели рисунка и их восемь соседей."""
    matching_reference_pixel_count = len(reference_pixels & drawing_neighborhood)
    reference_neighborhood = pixel_neighborhood(reference_pixels)
    uncovered_drawing_pixels = drawing_pixels - reference_neighborhood
    comparison_pixel_count = len(reference_pixels) + len(uncovered_drawing_pixels)
    if comparison_pixel_count == 0:
        return 100
    return 100 * matching_reference_pixel_count / comparison_pixel_count


def load_references(canvas_size):
    references = []
    skipped = 0
    for path in sorted(REFERENCE_DIR.rglob("*.json")):
        try:
            matrix = load_example_matrix(path, canvas_size)
        except (OSError, ValueError):
            skipped += 1
            continue

        pixels = _aligned_pixels(matrix)
        if pixels:
            references.append((path.relative_to(REFERENCE_DIR).as_posix(), matrix, pixels))
        else:
            skipped += 1
    return references, skipped


def rank_references(matrix, references, *, with_tolerance=False):
    drawing_pixels = _aligned_pixels(matrix)
    if not drawing_pixels:
        return None

    drawing_neighborhood = pixel_neighborhood(drawing_pixels) if with_tolerance else None
    matches = []
    for path, reference_matrix, reference_pixels in references:
        exact_score = exact_pixel_similarity(drawing_pixels, reference_pixels)
        score = exact_score
        if drawing_neighborhood is not None:
            score = tolerant_pixel_similarity(drawing_pixels, reference_pixels, drawing_neighborhood)
        matches.append((score, exact_score, path, reference_matrix))
    matches.sort(key=lambda match: (-match[0], -match[1], match[2]))
    return [(score, path, reference) for score, _, path, reference in matches[:10]]


def save_example(matrix, answer, measurements=None):
    if type(answer) is not int or not 0 <= answer <= 9:
        raise ValueError("answer должен быть целым числом от 0 до 9")

    root = EVAL_DIR if measurements is None else REFERENCE_DIR
    directory = root / str(answer)
    example = {"matrix": matrix, **(measurements or {}), "answer": answer}
    directory.mkdir(parents=True, exist_ok=True)
    number = 1 + max(
        (int(match[1]) for path in directory.iterdir()
         if (match := re.fullmatch(r"example_([0-9]+)\.json", path.name))),
        default=0,
    )
    with TemporaryDirectory(dir=directory) as staging:
        pending = Path(staging) / "example.json"
        pending.write_text(json.dumps(example, indent=2) + "\n", encoding="utf-8")
        # Публикуем готовый JSON, не перезаписывая пример другого процесса.
        while True:
            destination = directory / f"example_{number}.json"
            try:
                destination.hardlink_to(pending)
            except FileExistsError:
                number += 1
            else:
                return destination
