from aiogram import Router, types, F
from aiogram.filters import Command
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, LabeledPrice, PreCheckoutQuery
from datetime import datetime, timezone
import logging

from config import PROVIDER_TOKEN, DEVELOPER_ID
from database import (
    get_user_subscription, create_or_update_subscription,
    activate_trial, has_active_trial, get_trial_days_left, has_used_trial,
    check_subscription_valid
)

logger = logging.getLogger(__name__)
router = Router()

# --- ТАРИФЫ ---
PLANS = {
    "basic": {
        "name": "Базовый",
        "stars": 50,
        "rub": 149,
        "desc": "До 3 групп, 100 слов",
        "groups": 3,
        "words": 100
    },
    "pro": {
        "name": "PRO",
        "stars": 150,
        "rub": 449,
        "desc": "До 10 групп, 500 слов",
        "groups": 10,
        "words": 500
    },
    "business": {
        "name": "Бизнес",
        "stars": 400,
        "rub": 1199,
        "desc": "Безлимит групп, 2000 слов",
        "groups": 999,
        "words": 2000
    }
}

# --- КОМАНДА /subscribe ---
@router.message(Command("subscribe"))
async def cmd_subscribe(message: types.Message):
    user_id = message.from_user.id
    
    # Проверяем, есть ли активный пробный период
    if has_active_trial(user_id):
        days_left = get_trial_days_left(user_id)
        await message.answer(
            f"🎁 *У вас активен пробный период!*\n\n"
            f"⏳ Осталось дней: *{days_left}*\n\n"
            f"После окончания пробного периода вы сможете оформить подписку.\n\n"
            f"📌 *Тарифы:*\n"
            f"⭐ Базовый — 50 Stars / 149 ₽\n"
            f"⭐ PRO — 150 Stars / 449 ₽\n"
            f"⭐ Бизнес — 400 Stars / 1199 ₽",
            parse_mode="Markdown"
        )
        return
    
    # Проверяем, есть ли уже активная подписка
    subscription = get_user_subscription(user_id)
    if subscription and subscription.active and subscription.plan != "trial":
        days_left = (subscription.end_date - datetime.now(timezone.utc)).days if subscription.end_date else 30
        await message.answer(
            f"✅ *У вас уже есть активная подписка!*\n\n"
            f"📌 Тариф: *{subscription.plan}*\n"
            f"⏳ Осталось дней: *{days_left}*\n"
            f"📊 Групп: *{subscription.groups_limit}*\n"
            f"📝 Слов: *{subscription.words_limit}*\n\n"
            "Хотите продлить? Нажмите /subscribe снова.",
            parse_mode="Markdown"
        )
        return
    
    # Проверяем, использовал ли пользователь пробный период
    if has_used_trial(user_id):
        text = "💎 *Подписка WordBan Bot*\n\n"
        text += "Вы уже использовали пробный период. Оформите платную подписку:\n\n"
    else:
        text = "💎 *Подписка WordBan Bot*\n\n"
        text += "🎁 *У вас есть возможность получить 3 дня бесплатно!*\n"
        text += "Нажмите кнопку *«🎁 Пробный период»* ниже.\n\n"
        text += "Или выберите платный тариф:\n\n"
    
    text += f"📌 *Базовый* — 50 ⭐ / 149 ₽\n"
    text += f"📌 *PRO* — 150 ⭐ / 449 ₽\n"
    text += f"📌 *Бизнес* — 400 ⭐ / 1199 ₽"
    
    # Создаём кнопки
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🎁 Пробный период (3 дня)", callback_data="trial_start")],
        [
            InlineKeyboardButton(text=f"⭐ Базовый (50⭐)", callback_data="plan_basic"),
            InlineKeyboardButton(text=f"💳 Базовый (149₽)", callback_data="card_basic")
        ],
        [
            InlineKeyboardButton(text=f"⭐ PRO (150⭐)", callback_data="plan_pro"),
            InlineKeyboardButton(text=f"💳 PRO (449₽)", callback_data="card_pro")
        ],
        [
            InlineKeyboardButton(text=f"⭐ Бизнес (400⭐)", callback_data="plan_business"),
            InlineKeyboardButton(text=f"💳 Бизнес (1199₽)", callback_data="card_business")
        ]
    ])
    
    await message.answer(text, parse_mode="Markdown", reply_markup=keyboard)

# --- КНОПКА "ПРОБНЫЙ ПЕРИОД" ---
@router.callback_query(F.data == "trial_start")
async def handle_trial_start(callback: types.CallbackQuery):
    user_id = callback.from_user.id
    
    if has_used_trial(user_id):
        await callback.message.edit_text(
            "❌ Вы уже использовали пробный период!\n\n"
            "Оформите платную подписку: /subscribe",
            parse_mode="Markdown"
        )
        await callback.answer()
        return
    
    activate_trial(user_id, days=3)
    
    await callback.message.edit_text(
        "🎉 *Пробный период активирован!*\n\n"
        "Вы получили 3 дня бесплатного доступа ко всем функциям бота.\n\n"
        "📌 *Что доступно:*\n"
        "✅ Модерация чатов\n"
        "✅ Авто-репост\n"
        "✅ Замена ссылок\n\n"
        "⏳ *Осталось дней:* 3\n\n"
        "💰 После окончания пробного периода оформите подписку: /subscribe",
        parse_mode="Markdown"
    )
    
    await callback.answer("🎁 Пробный период активирован!")

# --- ОБРАБОТКА КНОПКИ ⭐ (ДЕМО-ОПЛАТА) ---
@router.callback_query(F.data.startswith("plan_"))
async def handle_plan(callback: types.CallbackQuery):
    plan_key = callback.data.split("_")[1]
    plan = PLANS.get(plan_key)
    user_id = callback.from_user.id
    
    if not plan:
        await callback.answer("❌ Ошибка!")
        return
    
    # --- ИМИТАЦИЯ ОПЛАТЫ ---
    await callback.message.edit_text(
        f"💳 *Обработка платежа...*\n\n"
        f"Тариф: *{plan['name']}*\n"
        f"Сумма: *{plan['stars']} ⭐*\n\n"
        "🔄 Подождите...",
        parse_mode="Markdown"
    )
    
    # --- АКТИВАЦИЯ ПОДПИСКИ ---
    create_or_update_subscription(
        user_id=user_id,
        plan=plan_key,
        groups_limit=plan['groups'],
        words_limit=plan['words'],
        duration_days=30
    )
    
    await callback.message.edit_text(
        f"🎉 *Подписка активирована!*\n\n"
        f"📌 Тариф: *{plan['name']}*\n"
        f"💰 Оплачено: {plan['stars']} ⭐\n"
        f"📝 {plan['desc']}\n\n"
        f"✅ Подписка действует 30 дней.",
        parse_mode="Markdown"
    )
    
    await callback.answer("✅ Подписка активирована!")

# --- ОБРАБОТКА КНОПКИ 💳 (карта) ---
@router.callback_query(F.data.startswith("card_"))
async def handle_card(callback: types.CallbackQuery):
    plan_key = callback.data.split("_")[1]
    plan = PLANS.get(plan_key)
    
    await callback.message.edit_text(
        f"💳 *Оплата картой*\n\n"
        f"Тариф: *{plan['name']}*\n"
        f"Сумма: *{plan['rub']} ₽*\n\n"
        "🔧 Оплата картой в разработке.\n"
        "Пожалуйста, используйте Telegram Stars (кнопка ⭐).",
        parse_mode="Markdown"
    )
    await callback.answer()

# --- КОМАНДА /status ---
@router.message(Command("status"))
async def cmd_status(message: types.Message):
    user_id = message.from_user.id
    
    # Проверяем пробный период
    if has_active_trial(user_id):
        days_left = get_trial_days_left(user_id)
        await message.answer(
            f"🎁 *Пробный период активен!*\n\n"
            f"⏳ Осталось дней: *{days_left}*\n"
            f"📊 Групп: *3*\n"
            f"📝 Слов: *50*\n\n"
            f"После окончания оформите подписку: /subscribe",
            parse_mode="Markdown"
        )
        return
    
    subscription = get_user_subscription(user_id)
    
    if not subscription or not subscription.active:
        await message.answer(
            "📊 *Статус подписки*\n\n"
            "❌ У вас нет активной подписки.\n"
            "Оформите: /subscribe",
            parse_mode="Markdown"
        )
        return
    
    days_left = (subscription.end_date - datetime.now(timezone.utc)).days if subscription.end_date else 30
    
    text = f"""
✅ *Ваша подписка активна!*

📌 План: *{subscription.plan}*
📅 Действует до: *{subscription.end_date.strftime('%d.%m.%Y') if subscription.end_date else 'Бессрочно'}*
⏳ Осталось дней: *{days_left}*
📊 Групп: *{subscription.groups_limit}*
📝 Слов: *{subscription.words_limit}*

💡 Чтобы продлить, нажмите /subscribe
"""
    await message.answer(text, parse_mode="Markdown")

# --- КОМАНДА /start_trial (только для админа) ---
@router.message(Command("start_trial"))
async def cmd_start_trial(message: types.Message):
    if message.from_user.id != DEVELOPER_ID:
        await message.answer("❌ У вас нет прав!")
        return
    
    args = message.text.split()
    if len(args) < 2:
        await message.answer(
            "❓ Использование:\n"
            "`/start_trial 123456789` — выдать пробный период пользователю\n"
            "`/start_trial @username` — выдать по username",
            parse_mode="Markdown"
        )
        return
    
    target = args[1]
    user_id = None
    
    if target.startswith("@"):
        try:
            user = await message.bot.get_chat(target)
            user_id = user.id
        except:
            await message.answer("❌ Пользователь не найден!")
            return
    else:
        try:
            user_id = int(target)
        except:
            await message.answer("❌ Неверный формат ID!")
            return
    
    if has_used_trial(user_id):
        await message.answer(f"❌ Пользователь уже использовал пробный период!")
        return
    
    activate_trial(user_id, days=3)
    
    await message.answer(
        f"✅ Пробный период активирован!\n\n"
        f"👤 Пользователь: {user_id}\n"
        f"📅 Длительность: 3 дня"
    )
    
    try:
        await message.bot.send_message(
            chat_id=user_id,
            text="🎉 *Пробный период активирован!*\n\n"
                 "Вы получили 3 дня бесплатного доступа ко всем функциям бота.\n\n"
                 "📌 *Что доступно:*\n"
                 "✅ Модерация чатов\n"
                 "✅ Авто-репост\n"
                 "✅ Замена ссылок\n\n"
                 "💰 После окончания пробного периода оформите подписку: /subscribe",
            parse_mode="Markdown"
        )
    except:
        pass