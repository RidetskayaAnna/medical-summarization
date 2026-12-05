
import csv
import os
import re

from rouge_score import rouge_scorer, tokenizers


BASE_DIR = os.path.dirname(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
)

INPUT_FILE = os.path.join(
    BASE_DIR, "data", "processed", "results_test.csv"
)

OUTPUT_FILE = os.path.join(
    BASE_DIR, "data", "processed", "errors_analysis.csv"
)


class RussianTokenizer(tokenizers.Tokenizer):
    """Токенизатор ROUGE с поддержкой русских и английских слов."""

    def tokenize(self, text):
        return re.findall(r"[а-яёa-z0-9]+", text.lower())


def clean_text(text):
    """Очищает текст от лишних пробелов."""

    if not text:
        return ""

    return " ".join(text.split())


def find_worst_errors():
    scorer = rouge_scorer.RougeScorer(
        ["rougeL"],
        tokenizer=RussianTokenizer()
    )

    data = []

    with open(INPUT_FILE, mode="r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)

        required_columns = {
            "id",
            "reference_summary",
            "few_shot_summary"
        }

        if not reader.fieldnames or not required_columns.issubset(
            reader.fieldnames
        ):
            print("Ошибка: В results_test.csv отсутствуют необходимые столбцы.")
            return

        for row in reader:
            reference = clean_text(row.get("reference_summary"))
            prediction = clean_text(row.get("few_shot_summary"))

            # Пропускаем пустые результаты и ошибки API
            if (
                not reference
                or not prediction
                or prediction.startswith("ОШИБКА")
            ):
                continue

            score = scorer.score(
                reference,
                prediction
            )["rougeL"].fmeasure

            row["rouge_score"] = score
            data.append(row)

    if not data:
        print("Ошибка: Нет корректных данных для анализа.")
        return

    # Сортируем примеры от наименьшего ROUGE-L к наибольшему
    data.sort(key=lambda x: x["rouge_score"])
    worst_10 = data[:10]

    with open(
        OUTPUT_FILE,
        mode="w",
        newline="",
        encoding="utf-8-sig"
    ) as f:
        fieldnames = [
            "id",
            "rouge_score",
            "reference_summary",
            "few_shot_summary",
            "full_history"
        ]

        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()

        for row in worst_10:
            writer.writerow({
                "id": row.get("id", ""),
                "rouge_score": f"{row['rouge_score']:.4f}",
                "reference_summary": row["reference_summary"],
                "few_shot_summary": row["few_shot_summary"],
                "full_history": row.get("full_history", "")
            })

    print(
        f"Анализ завершен. Найдено {len(worst_10)} "
        "примеров с наименьшим ROUGE-L."
    )

    for row in worst_10:
        print(
            f"ID: {row.get('id', '')} | "
            f"ROUGE-L: {row['rouge_score']:.4f}"
        )


if __name__ == "__main__":
    find_worst_errors()
