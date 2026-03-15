"""
handlers/recipe.py — Retsept qo'shish va ro'yxatini ko'rish handlerlari.
"""

from aiogram import Router, F
from aiogram.types import Message
from aiogram.fsm.context import FSMContext

from database import (
    add_product, add_recipe_item,
    get_all_recipes_grouped, get_material_by_id,
)
from keyboards import main_menu, cancel_keyboard
from states import AddRecipe

router = Router()


# ─────────────────────────────────────────────────────────────────────────────
# Retsept qo'shish — FSM
# ─────────────────────────────────────────────────────────────────────────────

@router.message(F.text == "➕ Retsept qo'shish")
async def cmd_add_recipe(message: Message, state: FSMContext) -> None:
    """Foydalanuvchidan dori nomi va tarkibini so'rash."""
    await state.set_state(AddRecipe.waiting_input)
    await message.answer(
        "💊 Retseptni quyidagi formatda kiriting:\n\n"
        "<code>DoriNomi; material_id:gramm, material_id:gramm</code>\n\n"
        "📌 Misol:\n"
        "<code>Analgin; 1:500, 2:200</code>\n\n"
        "ℹ️ material_id larni ko'rish uchun <b>📋 Xomashyolar ro'yxati</b> ni ishlating.",
        parse_mode="HTML",
        reply_markup=cancel_keyboard(),
    )


@router.message(AddRecipe.waiting_input, F.text != "❌ Bekor qilish")
async def process_recipe_input(message: Message, state: FSMContext) -> None:
    """Kiritilgan matnni tahlil qilib, bazaga yozadi."""
    text = message.text.strip()

    # Format: "DoriNomi; 1:500, 2:200"
    if ";" not in text:
        await message.answer(
            "❗ Format noto'g'ri. Iltimos, quyidagi ko'rinishda kiriting:\n"
            "<code>DoriNomi; material_id:gramm, ...</code>",
            parse_mode="HTML",
        )
        return

    parts = text.split(";", 1)
    product_name = parts[0].strip()
    ingredients_raw = parts[1].strip()

    if not product_name:
        await message.answer("❗ Dori nomi bo'sh bo'lmasligi kerak.")
        return

    # Har bir "material_id:gramm" ni tahlil qilamiz
    parsed_ingredients: list[tuple[int, float]] = []
    errors: list[str] = []

    for item in ingredients_raw.split(","):
        item = item.strip()
        if not item:
            continue
        if ":" not in item:
            errors.append(f"«{item}» — noto'g'ri format (material_id:gramm bo'lishi kerak)")
            continue
        mid_str, gramm_str = item.split(":", 1)
        try:
            mid = int(mid_str.strip())
            gramm = float(gramm_str.strip().replace(",", "."))
        except ValueError:
            errors.append(f"«{item}» — son o'qib bo'lmadi")
            continue

        # Material mavjudligini tekshirish
        mat = await get_material_by_id(mid)
        if mat is None:
            errors.append(f"ID={mid} — bunday xomashyo topilmadi")
            continue

        parsed_ingredients.append((mid, gramm))

    if errors:
        await message.answer(
            "❗ Quyidagi xatoliklar aniqlandi:\n" +
            "\n".join(f"  • {e}" for e in errors) +
            "\n\nIltimos, to'g'irlab qayta kiriting.",
        )
        return

    if not parsed_ingredients:
        await message.answer("❗ Kamida bitta ingredient kiritilishi kerak.")
        return

    # Bazaga yozish
    product_id = await add_product(product_name)
    for mat_id, grams in parsed_ingredients:
        await add_recipe_item(product_id, mat_id, grams)

    await state.clear()

    # Tasdiqlash xabari
    summary_lines = [f"  • Xomashyo ID={mid}: <b>{g} g</b>" for mid, g in parsed_ingredients]
    await message.answer(
        f"✅ Retsept saqlandi!\n\n"
        f"💊 Dori: <b>{product_name}</b>\n"
        f"🆔 Product ID: <b>{product_id}</b>\n\n"
        f"Tarkibi:\n" + "\n".join(summary_lines),
        parse_mode="HTML",
        reply_markup=main_menu(),
    )


# ─────────────────────────────────────────────────────────────────────────────
# Retseptlar ro'yxati
# ─────────────────────────────────────────────────────────────────────────────

@router.message(F.text == "📋 Retseptlar ro'yxati")
async def cmd_list_recipes(message: Message) -> None:
    """Barcha dorilar va retseptlarini chiqaradi."""
    rows = await get_all_recipes_grouped()

    if not rows:
        await message.answer("📭 Retseptlar ro'yxati bo'sh.")
        return

    # Dorini guruhlash (product_id bo'yicha)
    grouped: dict[int, dict] = {}
    for row in rows:
        pid = row["product_id"]
        if pid not in grouped:
            grouped[pid] = {"name": row["product_name"], "items": []}
        grouped[pid]["items"].append(
            f"    {row['material_name']} — {row['quantity_grams']} g"
        )

    lines = ["<b>📋 Retseptlar ro'yxati:</b>\n"]
    for pid, data in grouped.items():
        lines.append(f"💊 <b>{data['name']}</b> (ID: {pid})")
        lines.extend(data["items"])
        lines.append("")  # bo'sh qator separator

    await message.answer("\n".join(lines), parse_mode="HTML")
