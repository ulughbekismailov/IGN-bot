"""
middlewares/admin_check.py

Har bir kelgan Message va CallbackQuery ni ushlab:
  - Foydalanuvchini users jadvaliga yozadi (upsert)
  - Admin ekanligini tekshiradi
  - Admin bo'lmasa Message ni to'sadi (/start bundan mustasno)
  - Admin bo'lmagan user faqat quyidagi callbacklarni bosa oladi:
      req_admin:*   — adminlik so'rash
    Boshqa barcha callbacklar admin uchun.
"""

from typing import Any, Awaitable, Callable

from aiogram import BaseMiddleware
from aiogram.types import Message, CallbackQuery, TelegramObject

from database import is_admin, upsert_user

# Admin bo'lmagan user ham bosa oladigan callback prefikslari
PUBLIC_CALLBACKS = ("req_admin:",)


class AdminCheckMiddleware(BaseMiddleware):

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:

        # ── Message ──────────────────────────────────────────────────────────
        if isinstance(event, Message):
            user = event.from_user
            if user is None:
                return  # bot xabari — o'tkazib yuborish

            # Har doim users jadvalini yangilash
            await upsert_user(user.id, user.full_name, user.username)

            # /start HAMISHA o'tadi (admin va non-admin uchun)
            if event.text and event.text.startswith("/start"):
                return await handler(event, data)

            # Admin tekshiruvi — admin bo'lmasa to'xtat
            if not await is_admin(user.id):
                return  # handlerga o'tkazmaymiz, javob ham bermaymiz

            return await handler(event, data)

        # ── CallbackQuery ─────────────────────────────────────────────────────
        if isinstance(event, CallbackQuery):
            user = event.from_user
            callback_data = event.data or ""

            # Public callbacklar — admin bo'lmagan user ham bosa oladi
            if any(callback_data.startswith(prefix) for prefix in PUBLIC_CALLBACKS):
                return await handler(event, data)

            # Qolgan barcha callbacklar faqat adminlar uchun
            if not await is_admin(user.id):
                await event.answer("⛔ Sizda ruxsat yo'q.", show_alert=True)
                return

            return await handler(event, data)

        # Boshqa event turlar — to'g'ridan-to'g'ri o'tkazish
        return await handler(event, data)
