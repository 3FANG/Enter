import argparse
import json
from pathlib import Path

from digit_examples import (
    CANVAS_SIZE,
    EVAL_DIR,
    REFERENCE_DIR,
    filled_pixels,
    load_example,
    load_references,
    rank_references,
)


def read_example(path):
    try:
        example = load_example(path, CANVAS_SIZE)
    except (OSError, ValueError) as error:
        raise ValueError(f"{path} — {error}") from error

    answer = example.get("answer")
    if type(answer) is not int or not 0 <= answer <= 9:
        raise ValueError(f"{path} — answer должен быть целым числом от 0 до 9.")
    return example


def summarize(correct, total):
    return {"correct": correct, "total": total, "accuracy_percent": 100 * correct / total}


def evaluate():
    references, skipped = load_references(CANVAS_SIZE)
    if not references:
        raise ValueError(f"{REFERENCE_DIR} — нет подходящих эталонов.")
    reference_answers = {name: read_example(REFERENCE_DIR / name)["answer"] for name, _, _ in references}

    examples = {}
    for path in sorted(EVAL_DIR.glob("*/*.json")):
        example = read_example(path)
        if str(example["answer"]) != path.parent.name:
            raise ValueError(f"{path} — answer не совпадает с названием папки.")
        if not filled_pixels(example["matrix"]):
            raise ValueError(f"{path} — матрица пустая.")
        examples.setdefault(path.parent.name, {})[path.name] = example["matrix"]
    if not examples:
        raise ValueError(f"{EVAL_DIR} — нет тестовых примеров в папках цифр.")

    report = {"references": {"loaded": len(references), "skipped": skipped}}
    for mode, with_tolerance in (("exact", False), ("with_tolerance", True)):
        digits = {}
        for digit, files in examples.items():
            answers = {}
            for name, matrix in files.items():
                best_match = rank_references(matrix, references, with_tolerance=with_tolerance)[0]
                answers[name] = reference_answers[best_match[1]]
            correct = sum(answer == int(digit) for answer in answers.values())
            digits[digit] = {"answers": answers, "summary": summarize(correct, len(answers))}

        correct = sum(group["summary"]["correct"] for group in digits.values())
        total = sum(group["summary"]["total"] for group in digits.values())
        report[mode] = {"digits": digits, "summary": summarize(correct, total)}
    return report


def main():
    parser = argparse.ArgumentParser(description="Проверить оба режима распознавания на рисунках из evals/.")
    parser.add_argument("output", nargs="?", type=Path, default=Path("eval_results.json"), help="Путь к отчёту JSON")
    args = parser.parse_args()
    try:
        report = evaluate()
        with args.output.open("x", encoding="utf-8") as output:
            output.write(json.dumps(report, indent=2) + "\n")
    except FileExistsError:
        parser.exit(1, f"Файл {args.output} уже существует. Укажите другой путь.\n")
    except (OSError, ValueError) as error:
        parser.exit(1, f"Ошибка проверки. {error}\n")
    print(f"Отчёт сохранён в {args.output}.")


if __name__ == "__main__":
    main()
