from aiogram.filters import BaseFilter
from aiogram.types import Message
import re
from database import get_banned_words, get_group_settings

class BannedWordsFilter(BaseFilter):
    """Фильтр для проверки запрещенных слов"""
    
    async def __call__(self, message: Message) -> bool:
        if not message.text:
            return False
        
        # Если сообщение от бота, пропускаем
        if message.from_user.is_bot:
            return False
        
        # Проверяем, активен ли бот в этой группе
        # (будет вызвано в обработчике)
        return True

def check_banned_words(message_text, group_id):
    """Проверить сообщение на наличие запрещенных слов"""
    text_lower = message_text.lower()
    banned_words = get_banned_words(group_id)
    
    for word in banned_words:
        # Простое вхождение или регулярное выражение
        if word.startswith('regex:'):
            # Это регулярное выражение
            pattern = word[6:]  # Убираем 'regex:'
            if re.search(pattern, text_lower):
                return word
        else:
            # Обычное слово
            if word.lower() in text_lower:
                return word
    return None