import asyncio
import logging
from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.client.session.aiohttp import AiohttpSession
from aiohttp_socks import ProxyConnector
from config import BOT_TOKEN, DEVELOPER_ID
from datetime import datetime, timedelta, timezone
from database import SessionLocal, UserSubscription

# --- ИМПОРТ РОУТЕРОВ ---
from handlers import router
from payments import router as payments_router
from reposter import router as reposter_router
from reposter import check_new_posts
from captcha import router as captcha_router

logging.basicConfig(level=logging.INFO)

dp = Dispatcher()

dp.include_router(router)
dp.include_router(payments_router)
dp.include_router(reposter_router)
dp.include_router(captcha_router)

async def check_expiring_trials(bot):
    while True:
        try:
            session = SessionLocal()
            now = datetime.now(timezone.utc)
            tomorrow = now + timedelta(days=1)
            expiring = session.query(UserSubscription).filter(
                UserSubscription.plan == "trial",
                UserSubscription.active == True,
                UserSubscription.trial_end <= tomorrow,
                UserSubscription.trial_end > now
            ).all()
            for sub in expiring:
                try:
                    await bot.send_message(
                        chat_id=sub.user_id,
                        text="⏰ *Ваш пробный период заканчивается завтра!*\n\n"
                             "Чтобы продолжить пользоваться ботом, оформите подписку: /subscribe",
                        parse_mode="Markdown"
                    )
                except:
                    pass
            session.close()
        except Exception as e:
            logging.error(f"Ошибка в проверке пробных периодов: {e}")
        await asyncio.sleep(86400)

async def main():
    # --- НАСТРОЙКА SOCKS5 ПРОКСИ ---
    PROXY_URL = "socks5://127.0.0.1:1443"  # ← СВОЙ АДРЕС
    
    # Создаём коннектор с прокси
    connector = ProxyConnector.from_url(PROXY_URL)
    
    # Создаём сессию
    session = AiohttpSession(connector=connector)
    
    bot = Bot(token=BOT_TOKEN, session=session, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    
    print("🤖 Бот запущен!")
    asyncio.create_task(check_new_posts(bot))
    asyncio.create_task(check_expiring_trials(bot))
    print("🔄 Репостер активен!")
    print("⏰ Проверка пробных периодов активна!")
    await dp.start_polling(bot)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("❌ Бот остановлен пользователем")