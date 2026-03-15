"""
bot.py — Asosiy kirish nuqtasi.

Ishga tushirish:
    python bot.py
"""

import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage

from config import BOT_TOKEN, ADMIN_ID
from database import init_db, ensure_super_admin

from handlers.auth       import router as auth_router
from handlers.material   import router as material_router
from handlers.recipe     import router as recipe_router
from handlers.production import router as production_router
from handlers.warehouse  import router as warehouse_router
from handlers.common     import router as common_router

from middlewares.admin_check import AdminCheckMiddleware

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


async def main() -> None:
    # 1. DB
    logger.info("Ma'lumotlar bazasi ishga tushirilmoqda...")
    await init_db()
    logger.info("factory.db tayyor.")

    # 2. Bot
    bot = Bot(token=BOT_TOKEN)

    # 3. Super-adminni bazaga yozish
    if ADMIN_ID:
        try:
            chat = await bot.get_chat(ADMIN_ID)
            full_name = getattr(chat, "full_name", None) or "Super Admin"
            username  = getattr(chat, "username", None)
        except Exception:
            full_name, username = "Super Admin", None

        await ensure_super_admin(ADMIN_ID, full_name, username)
        logger.info(f"Super-admin tayyor: ID={ADMIN_ID}")
    else:
        logger.warning("ADMIN_ID .env da sozlanmagan!")

    # 4. Dispatcher + Middleware
    dp = Dispatcher(storage=MemoryStorage())
    dp.message.middleware(AdminCheckMiddleware())
    dp.callback_query.middleware(AdminCheckMiddleware())

    # 5. Routerlar — TARTIB MUHIM:
    #
    #   auth_router      — req_admin / approve / reject callbacks
    #   material_router  — xomashyo CRUD
    #   recipe_router    — retsept CRUD
    #   production_router— ishlab chiqarish
    #   warehouse_router — ombor / ogohlantirishlar
    #   common_router    — OXIRIDA: /start (admin+non-admin), cancel, fallback
    #
    dp.include_router(auth_router)
    dp.include_router(material_router)
    dp.include_router(recipe_router)
    dp.include_router(production_router)
    dp.include_router(warehouse_router)
    dp.include_router(common_router)

    # 6. Polling
    logger.info("Bot ishga tushdi. To'xtatish: Ctrl+C")
    try:
        await dp.start_polling(
            bot,
            allowed_updates=dp.resolve_used_update_types(),
        )
    finally:
        await bot.session.close()
        logger.info("Bot to'xtatildi.")


if __name__ == "__main__":
    asyncio.run(main())
