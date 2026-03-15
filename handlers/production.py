"""
handlers/production.py — Ishlab chiqarish handlerlari.

Jarayon:
  1. Foydalanuvchi "⚙️ Ishlab chiqarish" tugmasini bosadi
  2. Inline klaviatura orqali dori tanlaydi
  3. Dona sonini kiritadi
  4. Bot yetarlilikni tekshiradi va omborni yangilaydi
"""

from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext

from database import (
    get_all_products,
    get_product_by_id,
    get_recipe_for_product,
    get_material_by_id,
    update_stock,
    add_production_batch,
)
from keyboards import main_menu, cancel_keyboard, products_inline_keyboard
from states import ProduceDrug

router = Router()


# ─────────────────────────────────────────────────────────────────────────────
# 1-qadam: dorilar ro'yxatini inline klaviatura bilan ko'rsatish
# ─────────────────────────────────────────────────────────────────────────────

@router.message(F.text == "⚙️ Ishlab chiqarish")
async def cmd_produce(message: Message, state: FSMContext) -> None:
    """Mavjud dorilar ro'yxatini inline tugmalar bilan ko'rsatadi."""
    products = await get_all_products()

    if not products:
        await message.answer(
            "📭 Hozircha hech qanday dori retsepti yo'q.\n"
            "Avval <b>➕ Retsept qo'shish</b> dan foydalaning.",
            parse_mode="HTML",
        )
        return

    await state.set_state(ProduceDrug.waiting_product_selection)
    await message.answer(
        "💊 Qaysi dorini ishlab chiqarmoqchisiz?\n"
        "Quyidagi ro'yxatdan tanlang:",
        reply_markup=products_inline_keyboard(products),
    )


# ─────────────────────────────────────────────────────────────────────────────
# 2-qadam: callback — dori tanlandi, dona soni so'rash
# ─────────────────────────────────────────────────────────────────────────────

@router.callback_query(
    ProduceDrug.waiting_product_selection,
    F.data.startswith("produce_product:"),
)
async def process_product_selection(callback: CallbackQuery, state: FSMContext) -> None:
    """Tanlangan dorini saqlaydi va dona sonini so'raydi."""
    product_id = int(callback.data.split(":")[1])
    product = await get_product_by_id(product_id)

    if product is None:
        await callback.answer("❗ Dori topilmadi.", show_alert=True)
        return

    await state.update_data(product_id=product_id, product_name=product["name"])
    await state.set_state(ProduceDrug.waiting_quantity)

    await callback.message.edit_text(  # type: ignore[union-attr]
        f"✅ Tanlangan dori: <b>{product['name']}</b>\n\n"
        f"🔢 Necha dona ishlab chiqarilsin?",
        parse_mode="HTML",
    )
    await callback.message.answer(  # type: ignore[union-attr]
        "Dona sonini kiriting (musbat butun son):",
        reply_markup=cancel_keyboard(),
    )
    await callback.answer()


# ─────────────────────────────────────────────────────────────────────────────
# 3-qadam: dona soni kiritildi — tekshirish va ishlab chiqarish
# ─────────────────────────────────────────────────────────────────────────────

@router.message(ProduceDrug.waiting_quantity, F.text != "❌ Bekor qilish")
async def process_quantity(message: Message, state: FSMContext) -> None:
    """
    Retsept bo'yicha kerakli materiallarni hisoblab:
    - Yetarli bo'lsa: ombordan ayiradi, partiya yozadi.
    - Yetarli bo'lmasa: yetishmaydigan materiallarni ko'rsatadi.
    """
    try:
        quantity = int(message.text.strip())
        if quantity <= 0:
            raise ValueError
    except ValueError:
        await message.answer("❗ Iltimos, musbat butun son kiriting:")
        return

    data = await state.get_data()
    product_id: int = data["product_id"]
    product_name: str = data["product_name"]

    # Retsept qatorlarini olish
    recipe_items = await get_recipe_for_product(product_id)
    if not recipe_items:
        await message.answer(
            f"❗ <b>{product_name}</b> uchun retsept topilmadi.",
            parse_mode="HTML",
            reply_markup=main_menu(),
        )
        await state.clear()
        return

    # ── Har bir material uchun kerakli miqdorni hisoblash (gramdan kg ga) ──
    # quantity dona × quantity_grams g → / 1000 → kg
    needed: dict[int, dict] = {}
    for item in recipe_items:
        mid = item["material_id"]
        needed_kg = (item["quantity_grams"] * quantity) / 1000.0
        needed[mid] = {
            "name": item["material_name"],
            "needed_kg": needed_kg,
        }

    # ── Yetarlilik tekshiruvi ──
    shortages: list[str] = []
    for mid, info in needed.items():
        mat = await get_material_by_id(mid)
        if mat is None:
            shortages.append(f"  • {info['name']} — ombordan topilmadi")
            continue
        if mat["current_stock"] < info["needed_kg"]:
            shortages.append(
                f"  • {info['name']}: "
                f"kerak {info['needed_kg']:.3f} kg, "
                f"mavjud {mat['current_stock']:.3f} kg"
            )

    # ── Yetarli bo'lmasa ──
    if shortages:
        await message.answer(
            f"❌ <b>{product_name}</b> — {quantity} dona ishlab chiqarib bo'lmaydi!\n\n"
            f"⚠️ Yetishmaydi:\n" + "\n".join(shortages),
            parse_mode="HTML",
            reply_markup=main_menu(),
        )
        await state.clear()
        return

    # ── Yetarli bo'lsa: omborni yangilash ──
    usage_lines: list[str] = []
    for mid, info in needed.items():
        mat = await get_material_by_id(mid)
        new_stock = mat["current_stock"] - info["needed_kg"]  # type: ignore[index]
        await update_stock(mid, new_stock)
        usage_lines.append(
            f"  • {info['name']}: "
            f"−{info['needed_kg']:.3f} kg "
            f"(qoldi: {new_stock:.3f} kg)"
        )

    # Partiya yozuvi
    batch_id = await add_production_batch(product_id, quantity)

    await state.clear()
    await message.answer(
        f"✅ <b>{product_name}</b> — <b>{quantity} dona</b> ishlab chiqarildi!\n\n"
        f"📋 Partiya ID: <b>{batch_id}</b>\n\n"
        f"📉 Sarflangan xomashyolar:\n" + "\n".join(usage_lines),
        parse_mode="HTML",
        reply_markup=main_menu(),
    )
