import os
import csv
import nltk
from rouge_score import rouge_scorer
from bert_score import score as bert_score
import torch

# Скачиваем токенизаторы для NLTK (нужно для корректного разбиения на слова)
try:
    nltk.data.find('tokenizers/punkt')
except LookupError:
    nltk.download('punkt', quiet=True)

def clean_text(text):
    """Очищает текст от лишних пробелов."""
    if not text: return ""
    return " ".join(text.split())

def calculate_metrics(predictions, references):
    """
    Считает ROUGE-1, ROUGE-2, ROUGE-L и BERTScore (F1).
    Возвращает словарь со средними значениями.
    """
    # 1. ROUGE
    # use_stemmer=True позволяет считать слова с одинаковым корнем (например, "лечение" и "лечить")
    scorer = rouge_scorer.RougeScorer(['rouge1', 'rouge2', 'rougeL'], use_stemmer=True)
    
    r1_scores, r2_scores, rl_scores = [], [], []
    valid_preds, valid_refs = [], []

    for pred, ref in zip(predictions, references):
        pred_clean = clean_text(pred)
        ref_clean = clean_text(ref)
        
        # Пропускаем ошибки API или пустые строки
        if not pred_clean or pred_clean == "ОШИБКА" or not ref_clean:
            continue
            
        scores = scorer.score(ref_clean, pred_clean)
        r1_scores.append(scores['rouge1'].fmeasure)
        r2_scores.append(scores['rouge2'].fmeasure)
        rl_scores.append(scores['rougeL'].fmeasure)
        
        valid_preds.append(pred_clean)
        valid_refs.append(ref_clean)

    if not r1_scores:
        return {"rouge1": 0.0, "rouge2": 0.0, "rougeL": 0.0, "bertscore": 0.0}

    avg_r1 = sum(r1_scores) / len(r1_scores)
    avg_r2 = sum(r2_scores) / len(r2_scores)
    avg_rl = sum(rl_scores) / len(rl_scores)

        # 2. BERTScore (семантическое сходство)
    print("Подсчет BERTScore (это может занять минуту)...")
    try:
        P, R, F1 = bert_score(
            valid_preds, valid_refs, 
            lang="ru", 
            model_type="cointegrated/rubert-tiny2", 
            num_layers=2,  # <-- ВОТ ЭТА СТРОКА (Шаг 3)
            verbose=False,
            device="cuda" if torch.cuda.is_available() else "cpu"
        )
        avg_bert = F1.mean().item()
    except Exception as e:
        print(f"Ошибка при подсчете BERTScore: {e}")
        avg_bert = 0.0

    return {
        "rouge1": avg_r1,
        "rouge2": avg_r2,
        "rougeL": avg_rl,
        "bertscore": avg_bert
    }