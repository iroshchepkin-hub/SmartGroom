import re


# словарь ключевых слов
INTENT_KEYWORDS = {
    "greeting": ["привет", "здравствуй", "добрый день", "хай", "салют"],
    "book": ["записаться", "запись", "стрижка", "постричь", "запиши", "купание", "маникюр", "услуга"],
    "price": ["цена", "прайс", "стоимость", "сколько стоит", "руб"],
    "schedule": ["время", "расписание", "когда", "работает", "час", 'часы работы'],
    "goodbye": ["пока", "до свидания", "увидимся", "всего доброго"]
}

def detect_intent(text):
    text = text.lower()

    for intent,keywords in INTENT_KEYWORDS.items():
        for kw in keywords:
            if re.search(rf"\b{kw}\b", text):
                return intent
    return "other"
