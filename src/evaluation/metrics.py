
import re
from rouge_score import rouge_scorer, tokenizers
from bert_score import score as bert_score
import torch


class RussianTokenizer(tokenizers.Tokenizer):
    """Токенизатор ROUGE с поддержкой русских и английских слов."""

    def tokenize(self, text):
        return re.findall(r"[а-яёa-z0-9]+", text.lower())


def clean_text(text):
    """Очищает текст от лишних пробелов."""
    if not text:
        return ""

    return " ".join(text.split())


def calculate_metrics(predictions, references):
    """
    Рассчитывает ROUGE-1, ROUGE-2, ROUGE-L и BERTScore (F1).
    Возвращает словарь со средними значениями.
    """

    if len(predictions) != len(references):
        raise ValueError(
            "Количество предсказаний должно совпадать "
            "с количеством эталонных резюме."
        )

    # 1. Рассчитываем ROUGE с поддержкой кириллицы
    scorer = rouge_scorer.RougeScorer(
        ["rouge1", "rouge2", "rougeL"],
        tokenizer=RussianTokenizer()
    )

    r1_scores = []
    r2_scores = []
    rl_scores = []

    valid_preds = []
    valid_refs = []

    for pred, ref in zip(predictions, references):
        pred_clean = clean_text(pred)
        ref_clean = clean_text(ref)

        # Пропускаем ошибки API и пустые строки
        if (
            not pred_clean
            or pred_clean.startswith("ОШИБКА")
            or not ref_clean
        ):
            continue

        scores = scorer.score(ref_clean, pred_clean)

        r1_scores.append(scores["rouge1"].fmeasure)
        r2_scores.append(scores["rouge2"].fmeasure)
        rl_scores.append(scores["rougeL"].fmeasure)

        valid_preds.append(pred_clean)
        valid_refs.append(ref_clean)

    # Если нет корректных результатов, возвращаем None
    if not r1_scores:
        return {
            "rouge1": None,
            "rouge2": None,
            "rougeL": None,
            "bertscore": None
        }

    avg_r1 = sum(r1_scores) / len(r1_scores)
    avg_r2 = sum(r2_scores) / len(r2_scores)
    avg_rl = sum(rl_scores) / len(rl_scores)

    # 2. Рассчитываем BERTScore
    print("Подсчёт BERTScore (это может занять минуту)...")

    try:
        _, _, f1 = bert_score(
            valid_preds,
            valid_refs,
            lang="ru",
            model_type="cointegrated/rubert-tiny2",
            num_layers=2,
            verbose=False,
            device="cuda" if torch.cuda.is_available() else "cpu"
        )

        avg_bert = f1.mean().item()

    except Exception as e:
        print(f"Ошибка при подсчёте BERTScore: {e}")
        avg_bert = None

    return {
        "rouge1": avg_r1,
        "rouge2": avg_r2,
        "rougeL": avg_rl,
        "bertscore": avg_bert
    }
