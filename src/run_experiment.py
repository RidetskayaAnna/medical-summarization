import os
import csv
import sys

# Добавляем директорию src в путь для корректной работы импортов
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from models.extractive_baseline import get_extractive_summary
from models.zero_shot import get_zero_shot_summary
from models.few_shot import get_few_shot_summary
from evaluation.metrics import calculate_metrics


# Определяем пути к файлам
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INPUT_FILE = os.path.join(BASE_DIR, "data", "processed", "test.csv")
OUTPUT_FILE = os.path.join(BASE_DIR, "data", "processed", "results_test.csv")
METRICS_FILE = os.path.join(BASE_DIR, "data", "processed", "metrics_results.txt")

EXPECTED_TEST_SIZE = 50


def format_metric(value):
    """Форматирует метрику или выводит N/A, если значение отсутствует."""
    return f"{value:.4f}" if value is not None else "N/A"


def run_method(method, text, method_name):
    """Запускает метод суммаризации и обрабатывает возможные ошибки."""
    try:
        result = method(text)

        if not result:
            return "ОШИБКА: Пустой результат"

        return result

    except Exception as e:
        print(f"Ошибка метода {method_name}: {e}")
        return f"ОШИБКА: {e}"


def run_pipeline():
    # 1. Загружаем тестовые данные
    data = []

    try:
        with open(INPUT_FILE, mode="r", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)

            required_columns = {"full_history", "reference_summary"}

            if not reader.fieldnames or not required_columns.issubset(reader.fieldnames):
                print("Ошибка: В test.csv отсутствуют необходимые столбцы.")
                return

            for row in reader:
                if row.get("full_history") and row.get("reference_summary"):
                    data.append(row)

    except FileNotFoundError:
        print(f"Ошибка: Файл {INPUT_FILE} не найден!")
        return

    if not data:
        print("Ошибка: В тестовом файле нет корректных записей.")
        return

    if len(data) != EXPECTED_TEST_SIZE:
        print(
            f"Предупреждение: ожидалось {EXPECTED_TEST_SIZE} записей, "
            f"загружено {len(data)}."
        )

    print(f"Загружено {len(data)} записей. Начинаем обработку...")

    # Списки для сохранения результатов
    baselines = []
    zero_shots = []
    few_shots = []
    references = []

    # 2. Обрабатываем каждую запись
    with open(OUTPUT_FILE, mode="w", newline="", encoding="utf-8-sig") as f:
        fieldnames = [
            "id",
            "full_history",
            "reference_summary",
            "baseline_summary",
            "zero_shot_summary",
            "few_shot_summary"
        ]

        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()

        for i, row in enumerate(data):
            record_id = row.get("id", i)

            print(
                f"Обработка {i + 1}/{len(data)} "
                f"(ID: {record_id})..."
            )

            text = row["full_history"]
            ref_sum = row["reference_summary"]

            # Запускаем каждый метод независимо
            baseline_res = run_method(
                get_extractive_summary, text, "Baseline"
            )

            zero_shot_res = run_method(
                get_zero_shot_summary, text, "Zero-shot"
            )

            few_shot_res = run_method(
                get_few_shot_summary, text, "Few-shot"
            )

            # Сохраняем результаты для расчёта метрик
            references.append(ref_sum)
            baselines.append(baseline_res)
            zero_shots.append(zero_shot_res)
            few_shots.append(few_shot_res)

            # Записываем результаты в CSV
            writer.writerow({
                "id": record_id,
                "full_history": text,
                "reference_summary": ref_sum,
                "baseline_summary": baseline_res,
                "zero_shot_summary": zero_shot_res,
                "few_shot_summary": few_shot_res
            })

            f.flush()

    # 3. Рассчитываем метрики качества
    print("\nРасчёт метрик (ROUGE + BERTScore)...")

    metrics_baseline = calculate_metrics(baselines, references)
    metrics_zero = calculate_metrics(zero_shots, references)
    metrics_few = calculate_metrics(few_shots, references)

    # 4. Формируем таблицу результатов
    methods = [
        ("Baseline", metrics_baseline),
        ("Zero-shot", metrics_zero),
        ("Few-shot", metrics_few)
    ]

    header = (
        f"{'Метод':<15} | {'ROUGE-1':<8} | {'ROUGE-2':<8} | "
        f"{'ROUGE-L':<8} | {'BERTScore':<8}"
    )

    separator = "-" * len(header)

    lines = [
        "Сравнение метрик качества суммаризации",
        "=" * len(header),
        header,
        separator
    ]

    for method_name, metrics in methods:
        line = (
            f"{method_name:<15} | "
            f"{format_metric(metrics['rouge1']):<8} | "
            f"{format_metric(metrics['rouge2']):<8} | "
            f"{format_metric(metrics['rougeL']):<8} | "
            f"{format_metric(metrics['bertscore']):<8}"
        )

        lines.append(line)

    lines.append("=" * len(header))

    # 5. Сохраняем отчёт в файл
    with open(METRICS_FILE, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

    # Выводим результаты в консоль
    print("\n".join(lines))
    print(f"\nРезультаты сохранены в {METRICS_FILE}")
    print(f"Предсказания сохранены в {OUTPUT_FILE}")


if __name__ == "__main__":
    run_pipeline()
