from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder

def get_main_menu(group_id):
    builder = InlineKeyboardBuilder()
    builder.button(text="📝 Список слов", callback_data=f"list_words_{group_id}")
    builder.button(text="➕ Добавить слово", callback_data=f"add_word_{group_id}")
    builder.button(text="❌ Удалить слово", callback_data=f"remove_word_{group_id}")
    builder.button(text="⚙️ Настройки", callback_data=f"settings_{group_id}")
    builder.button(text="📊 Статистика", callback_data=f"stats_{group_id}")
    builder.button(text="🔐 Капча", callback_data=f"captcha_{group_id}")  # ← НОВАЯ КНОПКА
    builder.button(text="🔄 Репост", callback_data="repost_menu")
    builder.button(text="💎 Подписка", callback_data="show_subscription")
    builder.button(text="❓ Помощь", callback_data="help")
    builder.adjust(2)
    return builder.as_markup()

def get_cancel_button():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="❌ Отмена", callback_data="cancel")]
    ])

def get_settings_menu(group_id):
    builder = InlineKeyboardBuilder()
    builder.button(text="🔇 Удалять сообщения", callback_data=f"toggle_delete_{group_id}")
    builder.button(text="⚠️ Предупреждать", callback_data=f"toggle_warn_{group_id}")
    builder.button(text="🔨 Банить после предупреждений", callback_data=f"toggle_ban_{group_id}")
    builder.button(text="🔙 Назад", callback_data=f"back_{group_id}")
    builder.adjust(1)
    return builder.as_markup()