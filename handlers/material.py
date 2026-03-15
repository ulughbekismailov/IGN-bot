"""
handlers/material.py — Xomashyo qo'shish va ro'yxatini ko'rish handlerlari.
"""

from aiogram import Router, F
from aiogram.types import Message
from aiogram.fsm.context import FSMContext

from database import add_material, get_all_materials
from keyboards import main_menu, cancel_keyboard
from states import AddMaterial

router = Router()


# ─────────────────────────────────────────────────────────────────────────────
# Xomashyo qo'shish — FSM bosqichlari
# ─────────────────────────────────────────────────────────────────────────────

@router.message(F.text == "➕ Xomashyo qo'shish")
async def cmd_add_material(message: Message, state: FSMContext) -> None:
    """1-qadam: xomashyo nomini so'rash."""
    await state.set_state(AddMaterial.waiting_name)
    await message.answer(
        "📝 Xomashyo nomini kiriting:\n"
        "(masalan: Paratsetamol)",
        reply_markup=cancel_keyboard(),
    )


@router.message(AddMaterial.waiting_name, F.text != "❌ Bekor qilish")
async def process_material_name(message: Message, state: FSMContext) -> None:
    """2-qadam: birlikni so'rash."""
    await state.update_data(name=message.text.strip())
    await state.set_state(AddMaterial.waiting_unit)
    await message.answer(
        "⚖️ Birligini kiriting:\n"
        "(masalan: kg, litr, dona) — odatda <b>kg</b>",
        parse_mode="HTML",
        reply_markup=cancel_keyboard(),
    )


@router.message(AddMaterial.waiting_unit, F.text != "❌ Bekor qilish")
async def process_material_unit(message: Message, state: FSMContext) -> None:
    """3-qadam: boshlang'ich miqdorni so'rash."""
    await state.update_data(unit=message.text.strip())
    await state.set_state(AddMaterial.waiting_current_stock)
    await message.answer(
        "📦 Boshlang'ich miqdorini kiriting (sonli qiymat):\n"
        "(masalan: 100.5)",
        reply_markup=cancel_keyboard(),
    )


@router.message(AddMaterial.waiting_current_stock, F.text != "❌ Bekor qilish")
async def process_material_current_stock(message: Message, state: FSMContext) -> None:
    """4-qadam: minimal me'yorni so'rash."""
    try:
        current = float(message.text.strip().replace(",", "."))
    except ValueError:
        await message.answer("❗ Iltimos, faqat son kiriting. Qayta urinib ko'ring:")
        return

    await state.update_data(current_stock=current)
    await state.set_state(AddMaterial.waiting_min_stock)
    await message.answer(
        "⚠️ Minimal me'yorini kiriting (sonli qiymat):\n"
        "(masalan: 20)",
        reply_markup=cancel_keyboard(),
    )


@router.message(AddMaterial.waiting_min_stock, F.text != "❌ Bekor qilish")
async def process_material_min_stock(message: Message, state: FSMContext) -> None:
    """5-qadam: ma'lumotlarni bazaga yozish."""
    try:
        min_stock = float(message.text.strip().replace(",", "."))
    except ValueError:
        await message.answer("❗ Iltimos, faqat son kiriting. Qayta urinib ko'ring:")
        return

    data = await state.get_data()
    new_id = await add_material(
        name=data["name"],
        unit=data["unit"],
        current_stock=data["current_stock"],
        min_stock=min_stock,
    )
    await state.clear()
    await message.answer(
        f"✅ Xomashyo muvaffaqiyatli qo'shildi!\n\n"
        f"🆔 ID: <b>{new_id}</b>\n"
        f"📌 Nom: <b>{data['name']}</b>\n"
        f"⚖️ Birlik: <b>{data['unit']}</b>\n"
        f"📦 Boshlang'ich miqdor: <b>{data['current_stock']}</b>\n"
        f"⚠️ Minimal me'yor: <b>{min_stock}</b>",
        parse_mode="HTML",
        reply_markup=main_menu(),
    )


# ─────────────────────────────────────────────────────────────────────────────
# Xomashyolar ro'yxati
# ─────────────────────────────────────────────────────────────────────────────

@router.message(F.text == "📋 Xomashyolar ro'yxati")
async def cmd_list_materials(message: Message) -> None:
    """Barcha xomashyolarni jadval ko'rinishida chiqaradi."""
    materials = await get_all_materials()

    if not materials:
        await message.answer("📭 Xomashyolar ro'yxati bo'sh.")
        return

    # Jadval sarlavhasi
    lines = [
        "<b>📋 Xomashyolar ro'yxati:</b>\n",
        f"{'ID':<4} {'Nom':<20} {'Birlik':<6} {'Mavjud':<10} {'Min.me\'yor'}",
        "─" * 50,
    ]
    for m in materials:
        lines.append(
            f"{m['id']:<4} {m['name']:<20} {m['unit']:<6} "
            f"{m['current_stock']:<10.2f} {m['min_stock']:.2f}"
        )

    await message.answer(
        "<pre>" + "\n".join(lines) + "</pre>",
        parse_mode="HTML",
    )
