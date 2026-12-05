import os
import csv
import sys

# Добавляем текущую директорию в путь, чтобы работали импорты
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from models.extractive_baseline import get_extractive_summary
from models.zero_shot import get_zero_shot_summary
from models.few_shot import get_few_shot_summary
from evaluation.metrics import calculate_metrics

# Определяем пути
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INPUT_FILE = os.path.join(BASE_DIR, "data", "processed", "test.csv")
OUTPUT_FILE = os.path.join(BASE_DIR, "data", "processed", "results_test.csv")

def run_pipeline():
    # 1. Загружаем данные
    data = []
    try:
        with open(INPUT_FILE, mode='r', encoding='utf-8-sig') as f:
            reader = csv.DictReader(f)
            for row in reader:
                # Проверяем, что в файле есть нужные колонки
                if 'full_history' in row and 'reference_summary' in row:
                    data.append(row)
    except FileNotFoundError:
        print(f"Ошибка: Файл {INPUT_FILE} не найден!")
        print("Убедись, что файл test.csv лежит в папке data/processed/")
        return

    if not data:
        print("Ошибка: Файл пустой или в нем нет колонок 'full_history' и 'reference_summary'.")
        return

    print(f"Загружено {len(data)} записей. Начинаем обработку...")

    # Списки для сохранения результатов
    baselines = []
    zero_shots = []
    few_shots = []
    references = []

    # 2. Обрабатываем каждую запись
    with open(OUTPUT_FILE, mode='w', newline='', encoding='utf-8-sig') as f:
        fieldnames = ['id', 'full_history', 'reference_summary', 'baseline_summary', 'zero_shot_summary', 'few_shot_summary']
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()

        # Берем первые 5 записей для быстрой проверки, чтобы не ждать 15 минут
        # Когда убедишься, что работает, можешь убрать [:5] и обработать всё
        for i, row in enumerate(data): 
            print(f"Обработка {i+1}/{len(data)} (ID: {row.get('id', i)})...")
            
            text = row['full_history']
            ref_sum = row['reference_summary']
            
            # Запускаем три метода
            baseline_res = get_extractive_summary(text)
            zero_shot_res = get_zero_shot_summary(text)
            few_shot_res = get_few_shot_summary(text)
            
            # Сохраняем в списки для метрик
            references.append(ref_sum)
            baselines.append(baseline_res)
            zero_shots.append(zero_shot_res)
            few_shots.append(few_shot_res)
            
            # Записываем в файл
            writer.writerow({
                'id': row.get('id', i),
                'full_history': text,
                'reference_summary': ref_sum,
                'baseline_summary': baseline_res,
                'zero_shot_summary': zero_shot_res,
                'few_shot_summary': few_shot_res
            })
            f.flush()

        # 3. Считаем метрики
    print("\nРасчет метрик (ROUGE + BERTScore)...")
    metrics_baseline = calculate_metrics(baselines, references)
    metrics_zero = calculate_metrics(zero_shots, references)
    metrics_few = calculate_metrics(few_shots, references)

    # Сохраняем в файл
    metrics_file = os.path.join(BASE_DIR, "data", "processed", "metrics_results.txt")
    with open(metrics_file, "w", encoding="utf-8") as f:
        f.write("Сравнение метрик качества суммаризации\n")
        f.write("=" * 60 + "\n")
        f.write(f"{'Метод':<15} | {'ROUGE-1':<8} | {'ROUGE-2':<8} | {'ROUGE-L':<8} | {'BERTScore':<8}\n")
        f.write("-" * 60 + "\n")
        f.write(f"{'Baseline':<15} | {metrics_baseline['rouge1']:.4f}   | {metrics_baseline['rouge2']:.4f}   | {metrics_baseline['rougeL']:.4f}   | {metrics_baseline['bertscore']:.4f}\n")
        f.write(f"{'Zero-shot':<15} | {metrics_zero['rouge1']:.4f}   | {metrics_zero['rouge2']:.4f}   | {metrics_zero['rougeL']:.4f}   | {metrics_zero['bertscore']:.4f}\n")
        f.write(f"{'Few-shot':<15} | {metrics_few['rouge1']:.4f}   | {metrics_few['rouge2']:.4f}   | {metrics_few['rougeL']:.4f}   | {metrics_few['bertscore']:.4f}\n")

    # Выводим в консоль
    print("=" * 60)
    print(f"{'Метод':<15} | {'ROUGE-1':<8} | {'ROUGE-2':<8} | {'ROUGE-L':<8} | {'BERTScore':<8}")
    print("-" * 60)
    print(f"{'Baseline':<15} | {metrics_baseline['rouge1']:.4f}   | {metrics_baseline['rouge2']:.4f}   | {metrics_baseline['rougeL']:.4f}   | {metrics_baseline['bertscore']:.4f}")
    print(f"{'Zero-shot':<15} | {metrics_zero['rouge1']:.4f}   | {metrics_zero['rouge2']:.4f}   | {metrics_zero['rougeL']:.4f}   | {metrics_zero['bertscore']:.4f}")
    print(f"{'Few-shot':<15} | {metrics_few['rouge1']:.4f}   | {metrics_few['rouge2']:.4f}   | {metrics_few['rougeL']:.4f}   | {metrics_few['bertscore']:.4f}")
    print("=" * 60)
    print(f"Результаты сохранены в {metrics_file}")

if __name__ == "__main__":
    run_pipeline()