from aiogram import Router, types, F
from aiogram.filters import Command
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
import asyncio
import logging
import re

logger = logging.getLogger(__name__)
router = Router()

# --- ХРАНИЛИЩЕ ПРАВИЛ (временное, пока нет БД) ---
user_rules = {}  # {user_id: {"source": "t.me/source", "target": "t.me/target", "replace": {"old": "new"}}}

# --- КОМАНДА /repost ---
@router.message(Command("repost"))
async def cmd_repost(message: types.Message):
    """Панель управления репостом"""
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="➕ Добавить источник", callback_data="repost_add")],
        [InlineKeyboardButton(text="📋 Список источников", callback_data="repost_list")],
        [InlineKeyboardButton(text="❌ Удалить источник", callback_data="repost_delete")],
        [InlineKeyboardButton(text="🔗 Настройка замены ссылок", callback_data="repost_settings")],
        [InlineKeyboardButton(text="🔙 Назад", callback_data="back_to_panel")]
    ])
    
    await message.answer(
        "🔄 *Управление репостом*\n\n"
        "Я могу автоматически копировать посты из других каналов и заменять ссылки.\n\n"
        "📌 *Как работает:*\n"
        "1. Добавьте канал-источник\n"
        "2. Укажите, куда репостить\n"
        "3. Настройте замену ссылок\n"
        "4. Я буду автоматически копировать новые посты!\n\n"
        "⚠️ Бот должен быть администратором в обоих каналах!",
        parse_mode="Markdown",
        reply_markup=keyboard
    )

# --- ДОБАВЛЕНИЕ ИСТОЧНИКА ---
@router.callback_query(F.data == "repost_add")
async def repost_add(callback: types.CallbackQuery):
    await callback.message.edit_text(
        "➕ *Добавление источника*\n\n"
        "Отправьте мне ссылку на канал-источник в формате:\n"
        "`https://t.me/название_канала`\n\n"
        "Или просто username канала: `@название`\n\n"
        "После этого я попрошу указать целевой канал.",
        parse_mode="Markdown"
    )
    await callback.answer()

# --- СПИСОК ИСТОЧНИКОВ ---
@router.callback_query(F.data == "repost_list")
async def repost_list(callback: types.CallbackQuery):
    user_id = callback.from_user.id
    rules = user_rules.get(user_id, {})
    
    if not rules:
        await callback.message.edit_text(
            "📋 *Список источников*\n\n"
            "У вас пока нет настроенных источников.\n"
            "Добавьте: /repost → ➕ Добавить источник",
            parse_mode="Markdown"
        )
        await callback.answer()
        return
    
    text = "📋 *Ваши источники:*\n\n"
    for i, (source, data) in enumerate(rules.items(), 1):
        text += f"{i}. **{source}** → {data['target']}\n"
        text += f"   Замен: {len(data.get('replace', {}))} правил\n\n"
    
    await callback.message.edit_text(text, parse_mode="Markdown")
    await callback.answer()

# --- УДАЛЕНИЕ ИСТОЧНИКА ---
@router.callback_query(F.data == "repost_delete")
async def repost_delete(callback: types.CallbackQuery):
    user_id = callback.from_user.id
    rules = user_rules.get(user_id, {})
    
    if not rules:
        await callback.message.edit_text("❌ Нет источников для удаления.", parse_mode="Markdown")
        await callback.answer()
        return
    
    # Создаём кнопки для каждого правила
    keyboard = InlineKeyboardMarkup(inline_keyboard=[])
    for source in rules.keys():
        keyboard.inline_keyboard.append([
            InlineKeyboardButton(
                text=f"❌ {source}",
                callback_data=f"del_source_{source}"
            )
        ])
    keyboard.inline_keyboard.append([
        InlineKeyboardButton(text="🔙 Назад", callback_data="back_repost")
    ])
    
    await callback.message.edit_text(
        "❌ *Выберите источник для удаления:*",
        parse_mode="Markdown",
        reply_markup=keyboard
    )
    await callback.answer()

@router.callback_query(F.data.startswith("del_source_"))
async def delete_source(callback: types.CallbackQuery):
    user_id = callback.from_user.id
    source = callback.data.replace("del_source_", "")
    
    if user_id in user_rules and source in user_rules[user_id]:
        del user_rules[user_id][source]
        await callback.message.edit_text(f"✅ Источник {source} удалён!", parse_mode="Markdown")
    else:
        await callback.message.edit_text("❌ Источник не найден.", parse_mode="Markdown")
    
    await callback.answer()

# --- НАСТРОЙКА ЗАМЕНЫ ---
@router.callback_query(F.data == "repost_settings")
async def repost_settings(callback: types.CallbackQuery):
    await callback.message.edit_text(
        "🔗 *Настройка замены ссылок*\n\n"
        "Отправьте мне правила замены в формате:\n"
        "`старая_ссылка → новая_ссылка`\n\n"
        "Пример:\n"
        "`t.me/source → t.me/my_channel`\n\n"
        "Можно отправить несколько правил, каждое с новой строки.",
        parse_mode="Markdown"
    )
    await callback.answer()

# --- ОБРАБОТКА ТЕКСТОВЫХ СООБЩЕНИЙ ---
@router.message(F.text & F.chat.type == "private")
async def handle_repost_input(message: types.Message):
    text = message.text
    user_id = message.from_user.id
    
    # Проверяем, является ли сообщение ссылкой на канал
    if text.startswith(("https://t.me/", "http://t.me/", "@")):
        # Если это первый шаг (добавление источника)
        if user_id not in user_rules:
            user_rules[user_id] = {}
        
        # Сохраняем источник
        source = text
        await message.answer(
            f"✅ Источник сохранён: {source}\n\n"
            "Теперь укажите целевой канал (куда репостить):\n"
            "Отправьте ссылку вида `https://t.me/ваш_канал`",
            parse_mode="Markdown"
        )
        return
    
    # Проверяем правила замены
    if "→" in text or "->" in text:
        rules = parse_replace_rules(text)
        if rules:
            # Сохраняем правила для текущего пользователя
            if user_id in user_rules:
                for source in user_rules[user_id]:
                    if 'replace' not in user_rules[user_id][source]:
                        user_rules[user_id][source]['replace'] = {}
                    user_rules[user_id][source]['replace'].update(rules)
            
            await message.answer(
                f"✅ Сохранено {len(rules)} правил замены!\n\n"
                "Пример работы:\n"
                f"Было: `{list(rules.keys())[0]}` → Стало: `{list(rules.values())[0]}`",
                parse_mode="Markdown"
            )
        return
    
    # Проверяем, не является ли сообщение целевым каналом
    if user_id in user_rules:
        # Ищем последний добавленный источник без target
        for source in list(user_rules[user_id].keys()):
            if 'target' not in user_rules[user_id][source]:
                user_rules[user_id][source]['target'] = text
                await message.answer(
                    f"✅ Настроено!\n\n"
                    f"📥 Источник: {source}\n"
                    f"📤 Цель: {text}\n\n"
                    "🔗 Настройте замену ссылок через меню /repost",
                    parse_mode="Markdown"
                )
                return
    
    await message.answer(
        "❓ Я не понял.\n\n"
        "Отправьте ссылку на канал в формате:\n"
        "`https://t.me/название`\n\n"
        "Или правило замены:\n"
        "`старое → новое`",
        parse_mode="Markdown"
    )

# --- ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ ---
def parse_replace_rules(text):
    """Парсит правила замены из текста"""
    rules = {}
    lines = text.strip().split('\n')
    for line in lines:
        if '→' in line:
            old, new = line.split('→', 1)
        elif '->' in line:
            old, new = line.split('->', 1)
        else:
            continue
        rules[old.strip()] = new.strip()
    return rules

def replace_links(text, rules):
    """Заменяет ссылки в тексте по правилам"""
    result = text
    for old, new in rules.items():
        result = result.replace(old, new)
    return result

# --- ФОНОВАЯ ЗАДАЧА ДЛЯ РЕПОСТА ---
async def check_new_posts(bot):
    """Проверяет новые посты в источниках (запускается каждые 30 секунд)"""
    while True:
        try:
            for user_id, rules in user_rules.items():
                for source, data in rules.items():
                    # Здесь будет логика проверки новых постов
                    # Пока просто логируем
                    logger.info(f"Проверяю {source} → {data.get('target', 'не указан')}")
        except Exception as e:
            logger.error(f"Ошибка в репостере: {e}")
        await asyncio.sleep(30)

@router.callback_query(F.data == "back_repost")
async def back_repost(callback: types.CallbackQuery):
    await cmd_repost(callback.message)
    await callback.answer()

@router.callback_query(F.data == "back_to_panel")
async def back_to_panel(callback: types.CallbackQuery):
    from handlers import cmd_panel
    await cmd_panel(callback.message)
    await callback.answer()