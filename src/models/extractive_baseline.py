import re

def get_extractive_summary(text, max_length=300):
    """
    Настоящий экстрактивный Baseline.
    1. Разбивает текст на предложения.
    2. Оценивает каждое предложение по наличию ключевых слов.
    3. Выбирает самые важные, пока не достигнет лимита длины.
    """
    if not text:
        return ""

    # Ключевые слова, которые ищем в предложениях (в порядке приоритета)
    keywords = {
        "диагноз": 10,
        "аллерги": 8,
        "назначен": 6,
        "лечение": 5,
        "динамика": 4,
        "состояние": 3
    }

    # Разбиваем текст на предложения (по точкам, восклицательным и вопросительным знакам)
    # Используем регулярное выражение, чтобы не разбивать сокращения (например, "т.д.")
    sentences = re.split(r'(?<=[.!?])\s+', text)
    
    scored_sentences = []
    for i, sent in enumerate(sentences):
        sent = sent.strip()
        if len(sent) < 10: # Пропускаем слишком короткие обрывки
            continue
            
        sent_lower = sent.lower()
        score = 0
        
        # Даем баллы за ключевые слова
        for kw, weight in keywords.items():
            if kw in sent_lower:
                score += weight
                
        # Небольшой бонус за предложения в начале или конце текста (там часто диагноз/итог)
        if i == 0 or i == len(sentences) - 1:
            score += 1
            
        scored_sentences.append((score, i, sent))

    # Сортируем предложения по важности (от большего балла к меньшему)
    scored_sentences.sort(key=lambda x: x[0], reverse=True)

    # Собираем итоговый текст, пока не превысим лимит
    summary_parts = []
    current_length = 0
    
    # Сначала берем самые важные предложения
    for score, idx, sent in scored_sentences:
        if current_length + len(sent) <= max_length:
            summary_parts.append((idx, sent)) # Сохраняем оригинальный индекс для восстановления порядка
            current_length += len(sent) + 1
            
    # Восстанавливаем правильный порядок предложений (как в исходном тексте)
    summary_parts.sort(key=lambda x: x[0])
    
    result = " ".join([sent for idx, sent in summary_parts])
    
    # Если получилось слишком коротко (например, текст не имеет ключевых слов), берем просто начало
    if len(result) < 50:
        return text[:max_length] + "..." if len(text) > max_length else text
        
    return result