import re

def get_extractive_summary(text, max_length=300):
    """
    Настоящий Extractive Lead-N.
    Берет первые N предложений текста, пока не достигнет лимита длины.
    """
    if not text:
        return ""

    # Разбиваем текст на предложения
    sentences = re.split(r'(?<=[.!?])\s+', text.strip())
    
    summary_parts = []
    current_length = 0
    
    for sent in sentences:
        # Проверяем, поместится ли предложение в лимит
        if current_length + len(sent) + 1 <= max_length:
            summary_parts.append(sent)
            current_length += len(sent) + 1
        else:
            # Если предложение не влезает, прекращаем (это же Lead-N)
            break
            
    result = " ".join(summary_parts)
    
    # Если текст короткий и мы взяли всё — возвращаем как есть
    if not result:
         return text[:max_length] + "..."
         
    return result