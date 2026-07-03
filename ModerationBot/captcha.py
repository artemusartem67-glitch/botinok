from aiogram import Router, types, F
from aiogram.filters import ChatMemberUpdatedFilter, IS_NOT_MEMBER, IS_MEMBER
from aiogram.types import ChatMemberUpdated
import random
import asyncio
import logging
from datetime import datetime, timedelta, timezone
from database import is_captcha_enabled, toggle_captcha

logger = logging.getLogger(__name__)
router = Router()

# Хранилище ожидающих капчу
pending_captcha = {}

def generate_captcha():
    """Генерирует простой пример для капчи"""
    a = random.randint(1, 10)
    b = random.randint(1, 10)
    operators = ['+', '-']
    op = random.choice(operators)
    
    if op == '+':
        answer = a + b
    else:
        if a < b:
            a, b = b, a
        answer = a - b
    
    question = f"{a} {op} {b} = ?"
    return question, str(answer)

# --- ОБРАБОТЧИК НОВЫХ УЧАСТНИКОВ ---
@router.my_chat_member(ChatMemberUpdatedFilter(member_status_changed=IS_NOT_MEMBER >> IS_MEMBER))
async def welcome_with_captcha(event: ChatMemberUpdated):
    group_id = event.chat.id
    user = event.new_chat_member.user
    
    # Проверяем, включена ли капча
    if not is_captcha_enabled(group_id):
        await event.bot.send_message(
            chat_id=group_id,
            text=f"👋 Добро пожаловать, {user.first_name}!"
        )
        return
    
    question, answer = generate_captcha()
    
    pending_captcha[user.id] = {
        "question": question,
        "answer": answer,
        "group_id": group_id,
        "time": datetime.now(timezone.utc)
    }
    
    await event.bot.send_message(
        chat_id=group_id,
        text=f"🔐 *Проверка на бота*\n\n"
             f"Привет, {user.first_name}! 👋\n"
             f"Чтобы подтвердить, что ты не бот, реши простой пример:\n\n"
             f"**{question}**\n\n"
             f"Напиши ответ в чат.\n"
             f"⏳ У тебя есть 2 минуты!",
        parse_mode="Markdown"
    )
    
    asyncio.create_task(check_captcha_timeout(user.id, group_id, event.bot))

# --- ОБРАБОТЧИК ОТВЕТОВ НА КАПЧУ ---
@router.message(F.text & (F.chat.type == "group" | F.chat.type == "supergroup"))
async def handle_captcha_answer(message: types.Message):
    user_id = message.from_user.id
    group_id = message.chat.id
    
    if user_id not in pending_captcha:
        return
    
    captcha_data = pending_captcha[user_id]
    
    if captcha_data["group_id"] != group_id:
        return
    
    user_answer = message.text.strip()
    correct_answer = captcha_data["answer"]
    
    if user_answer == correct_answer:
        del pending_captcha[user_id]
        await message.answer(
            f"✅ {message.from_user.first_name}, капча пройдена! Добро пожаловать в чат! 🎉",
            delete_after=5
        )
        try:
            await message.delete()
        except:
            pass
    else:
        await message.answer(
            f"❌ Неправильно! Попробуй ещё раз. Пример: {captcha_data['question']}",
            delete_after=5
        )
        try:
            await message.delete()
        except:
            pass

# --- ПРОВЕРКА ТАЙМАУТА ---
async def check_captcha_timeout(user_id, group_id, bot):
    await asyncio.sleep(120)
    
    if user_id in pending_captcha:
        captcha_data = pending_captcha[user_id]
        if captcha_data["group_id"] == group_id:
            try:
                await bot.ban_chat_member(group_id, user_id)
                await bot.send_message(
                    group_id,
                    f"⏰ Время на капчу истекло. Пользователь исключён.",
                    delete_after=5
                )
                await bot.unban_chat_member(group_id, user_id)
            except Exception as e:
                logger.error(f"Ошибка при кике за капчу: {e}")
            finally:
                del pending_captcha[user_id]