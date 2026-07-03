from aiogram import Router, types, F
from aiogram.filters import Command
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton
from database import toggle_captcha, is_captcha_enabled

router = Router()

# --- КОМАНДА /start ---
@router.message(Command("start"))
async def cmd_start(message: Message):
    await message.answer(
        "🤖 WordBan Bot\n\n"
        "Я — универсальный помощник для владельцев Telegram-каналов и групп!\n\n"
        "📌 МОИ ВОЗМОЖНОСТИ:\n"
        "🛡️ Модерация чатов (фильтр слов, антиспам)\n"
        "🔐 Капча при вступлении (защита от ботов)\n"
        "🔄 Авто-репост постов с заменой ссылок\n"
        "💎 Подписка и пробный период\n\n"
        "📋 КОМАНДЫ:\n"
        "/panel — Панель управления модерацией (в группе)\n"
        "/captcha — Включить/выключить капчу (в группе)\n"
        "/repost — Автокопирование постов из других каналов\n"
        "/subscribe — Оформить подписку\n"
        "/status — Статус подписки\n"
        "/help — Полная справка по командам",
        parse_mode=None
    )

# --- КОМАНДА /help (БЕЗ ОШИБОК) ---
@router.message(Command("help"))
async def cmd_help(message: Message):
    await message.answer(
        "❓ ПОЛНАЯ СПРАВКА ПО КОМАНДАМ\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n"
        "🔹 ОСНОВНЫЕ КОМАНДЫ\n"
        "/start — Приветствие и список команд\n"
        "/help — Эта справка\n"
        "/status — Статус подписки\n\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n"
        "🛡️ МОДЕРАЦИЯ (в группе)\n"
        "/panel — Панель управления модерацией\n"
        "/captcha — Включить/выключить капчу\n"
        "/captcha_status — Статус капчи в группе\n\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n"
        "🔄 РЕПОСТ\n"
        "/repost — Настройка авто-копирования постов\n"
        "   • Добавьте канал-источник\n"
        "   • Укажите куда репостить\n"
        "   • Настройте замену ссылок\n\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n"
        "💎 ПОДПИСКА\n"
        "/subscribe — Оформить подписку или активировать пробный период\n"
        "/status — Проверить статус подписки\n\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n"
        "⚙️ ДЛЯ АДМИНИСТРАТОРОВ ГРУПП\n"
        "/panel — Открыть панель управления\n"
        "/captcha — Включить/выключить капчу\n"
        "/captcha_status — Проверить статус капчи\n\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n"
        "📌 КАК ИСПОЛЬЗОВАТЬ\n"
        "1️⃣ Добавьте бота в группу\n"
        "2️⃣ Сделайте его администратором\n"
        "3️⃣ Настройте модерацию через /panel\n"
        "4️⃣ Включите капчу через /captcha\n"
        "5️⃣ Настройте репост через /repost\n\n"
        "💡 Если у вас есть вопросы — пишите!",
        parse_mode=None  # ← ОТКЛЮЧАЕМ РАЗМЕТКУ
    )

# --- КОМАНДА /panel ---
@router.message(Command("panel"))
async def cmd_panel(message: Message):
    if message.chat.type == "private":
        await message.answer("ℹ️ Используйте /panel в группе, где я админ.")
        return
    
    member = await message.bot.get_chat_member(message.chat.id, message.from_user.id)
    if not member.is_chat_admin():
        await message.answer("❌ У вас нет прав администратора!")
        return
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📝 Список слов", callback_data="list_words")],
        [InlineKeyboardButton(text="➕ Добавить слово", callback_data="add_word")],
        [InlineKeyboardButton(text="❌ Удалить слово", callback_data="remove_word")],
        [InlineKeyboardButton(text="⚙️ Настройки", callback_data="settings")],
        [InlineKeyboardButton(text="📊 Статистика", callback_data="stats")],
        [InlineKeyboardButton(text="🔐 Капча", callback_data="captcha_menu")],
        [InlineKeyboardButton(text="🔄 Репост", callback_data="repost_menu")],
        [InlineKeyboardButton(text="💎 Подписка", callback_data="show_subscription")]
    ])
    
    await message.answer(
        f"🛠 ПАНЕЛЬ УПРАВЛЕНИЯ\n\nГруппа: {message.chat.title}",
        reply_markup=keyboard
    )

# --- КНОПКА "КАПЧА" ---
@router.callback_query(F.data == "captcha_menu")
async def captcha_menu_callback(callback: types.CallbackQuery):
    group_id = callback.message.chat.id
    
    member = await callback.bot.get_chat_member(group_id, callback.from_user.id)
    if not member.is_chat_admin():
        await callback.answer("❌ У вас нет прав администратора!", show_alert=True)
        return
    
    new_status = toggle_captcha(group_id)
    status_text = "🔐 ВКЛЮЧЕНА" if new_status else "🔓 ВЫКЛЮЧЕНА"
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(
            text=f"{'🟢 Включена' if new_status else '🔴 Выключена'}",
            callback_data="captcha_menu"
        )],
        [InlineKeyboardButton(text="🔙 Назад", callback_data="back_to_panel")]
    ])
    
    await callback.message.edit_text(
        f"🔐 УПРАВЛЕНИЕ КАПЧЕЙ\n\n"
        f"Статус: {status_text}\n\n"
        f"Новые участники {'будут проходить проверку' if new_status else 'НЕ будут проходить проверку'}.\n\n"
        f"Нажмите кнопку ниже, чтобы переключить:",
        reply_markup=keyboard
    )
    await callback.answer()

# --- КНОПКА "РЕПОСТ" ---
@router.callback_query(F.data == "repost_menu")
async def repost_menu_callback(callback: types.CallbackQuery):
    from reposter import cmd_repost
    await cmd_repost(callback.message)
    await callback.answer()

# --- КНОПКА "ПОДПИСКА" ---
@router.callback_query(F.data == "show_subscription")
async def show_subscription(callback: types.CallbackQuery):
    from payments import cmd_subscribe
    await cmd_subscribe(callback.message)
    await callback.answer()

# --- КНОПКА "НАЗАД" ---
@router.callback_query(F.data == "back_to_panel")
async def back_to_panel(callback: types.CallbackQuery):
    await cmd_panel(callback.message)
    await callback.answer()

# --- ЗАГЛУШКИ ДЛЯ КНОПОК ---
@router.callback_query(F.data == "list_words")
async def list_words_callback(callback: types.CallbackQuery):
    await callback.answer("📝 Список слов (в разработке)")

@router.callback_query(F.data == "add_word")
async def add_word_callback(callback: types.CallbackQuery):
    await callback.answer("➕ Добавить слово (в разработке)")

@router.callback_query(F.data == "remove_word")
async def remove_word_callback(callback: types.CallbackQuery):
    await callback.answer("❌ Удалить слово (в разработке)")

@router.callback_query(F.data == "settings")
async def settings_callback(callback: types.CallbackQuery):
    await callback.answer("⚙️ Настройки (в разработке)")

@router.callback_query(F.data == "stats")
async def stats_callback(callback: types.CallbackQuery):
    await callback.answer("📊 Статистика (в разработке)")

# --- КОМАНДА /captcha ---
@router.message(Command("captcha"))
async def cmd_captcha(message: Message):
    if message.chat.type == "private":
        await message.answer("ℹ️ Используйте эту команду в группе, где я админ.")
        return
    
    group_id = message.chat.id
    member = await message.bot.get_chat_member(group_id, message.from_user.id)
    if not member.is_chat_admin():
        await message.answer("❌ У вас нет прав администратора!")
        return
    
    new_status = toggle_captcha(group_id)
    status_text = "🔐 включена" if new_status else "🔓 выключена"
    
    await message.answer(
        f"✅ Капча {status_text}!\n\n"
        f"Новые участники {'будут проходить проверку' if new_status else 'не будут проходить проверку'}."
    )

# --- КОМАНДА /captcha_status ---
@router.message(Command("captcha_status"))
async def cmd_captcha_status(message: Message):
    if message.chat.type == "private":
        await message.answer("ℹ️ Используйте эту команду в группе, где я админ.")
        return
    
    group_id = message.chat.id
    enabled = is_captcha_enabled(group_id)
    status_text = "🔐 Включена" if enabled else "🔓 Выключена"
    
    await message.answer(
        f"📊 СТАТУС КАПЧИ В ЭТОЙ ГРУППЕ\n\n"
        f"Статус: {status_text}"
    )