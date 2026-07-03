import os
from pathlib import Path

# --- ТОКЕН БОТА ---
BOT_TOKEN = "8857455060:AAEd4uqmCLgp_cGiaBZ0MeTN-DP5DRxHDOU"  # ← ВСТАВЬ СВОЙ

# --- ID РАЗРАБОТЧИКА ---
DEVELOPER_ID = 123456789  # ← ВСТАВЬ СВОЙ ID

# --- ПУТЬ К БАЗЕ ДАННЫХ ---
DATABASE_PATH = Path(__file__).parent / "data" / "word_ban_bot.db"

# --- ТОКЕН ПРОВАЙДЕРА (ПОКА ПУСТО) ---
PROVIDER_TOKEN = ""

# --- ТАРИФЫ ---
SUBSCRIPTION_PRICES = {
    "basic": {
        "name": "Базовый",
        "description": "До 3 групп, базовый набор слов",
        "stars_price": 50,
        "rub_price": 149,
        "features": ["3 группы", "100 слов", "Базовая статистика"]
    },
    "pro": {
        "name": "PRO",
        "description": "До 10 групп, расширенный функционал",
        "stars_price": 150,
        "rub_price": 449,
        "features": ["10 групп", "500 слов", "Регулярные выражения", "Полная статистика"]
    },
    "business": {
        "name": "Бизнес",
        "description": "Неограниченно групп, приоритетная поддержка",
        "stars_price": 400,
        "rub_price": 1199,
        "features": ["Безлимит групп", "2000 слов", "Приоритетная поддержка"]
    }
}