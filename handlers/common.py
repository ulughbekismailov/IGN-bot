"""
handlers/common.py

/start — bitta handler, ichida admin/non-admin ajratiladi.
❌ Bekor qilish — FSM holatini tozalaydi.
Fallback — noma'lum xabarlar.
"""

from aiogram import Router, F
from aiogram.filters import CommandStart
from aiogram.types import Message
from aiogram.fsm.context import FSMContext

from database import is_admin
from keyboards import main_menu
from handlers.auth import request_admin_keyboard

router = Router()


@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext) -> None:
    """
    Yagona /start handler.
    - Admin bo'lsa: asosiy menyu
    - Admin bo'lmasa: adminlik so'rash tugmasi
    """
    user = message.from_user
    if user is None:
        return

    await state.clear()

    if await is_admin(user.id):
        await message.answer(
            f"👋 Assalomu alaykum, <b>{user.full_name}</b>!\n\n"
            "🏭 <b>Farmatsevtika ombori</b> boshqaruv botiga xush kelibsiz.\n\n"
            "Quyidagi tugmalardan birini tanlang 👇",
            parse_mode="HTML",
            reply_markup=main_menu(),
        )
    else:
        await message.answer(
            f"👋 Salom, <b>{user.full_name}</b>!\n\n"
            "🔒 Siz hali administrator emassiz.\n\n"
            "Botdan foydalanish uchun adminlik huquqi kerak.\n"
            "Quyidagi tugmani bosib, admindan ruxsat so'rang 👇",
            parse_mode="HTML",
            reply_markup=request_admin_keyboard(user.id),
        )


@router.message(F.text == "❌ Bekor qilish")
async def cmd_cancel(message: Message, state: FSMContext) -> None:
    """Istalgan FSM jarayonni bekor qiladi."""
    current_state = await state.get_state()
    if current_state is None:
        await message.answer(
            "ℹ️ Hozirda faol jarayon yo'q.",
            reply_markup=main_menu(),
        )
        return
    await state.clear()
    await message.answer(
        "❌ Jarayon bekor qilindi.\nAsosiy menyuga qaytdingiz.",
        reply_markup=main_menu(),
    )


@router.message()
async def unknown_message(message: Message) -> None:
    """Noma'lum buyruq fallback (faqat adminlarga yetib keladi)."""
    await message.answer(
        "❓ Noma'lum buyruq.\nIltimos, quyidagi tugmalardan birini ishlating 👇",
        reply_markup=main_menu(),
    )
