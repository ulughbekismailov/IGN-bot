"""
handlers/warehouse.py — Ombor qoldig'i va ogohlantirishlar handlerlari.
"""

from aiogram import Router, F
from aiogram.types import Message

from database import get_all_materials, get_low_stock_materials

router = Router()


# ─────────────────────────────────────────────────────────────────────────────
# Ombor qoldig'i
# ─────────────────────────────────────────────────────────────────────────────

@router.message(F.text == "📦 Ombor qoldig'i")
async def cmd_warehouse(message: Message) -> None:
    """Barcha materiallarning joriy qoldig'ini ko'rsatadi."""
    materials = await get_all_materials()

    if not materials:
        await message.answer("📭 Ombor bo'sh — hali xomashyo qo'shilmagan.")
        return

    lines = ["<b>📦 Ombor qoldig'i:</b>\n"]
    for m in materials:
        # Qoldi minimal me'yordan past bo'lsa, ⚠️ belgisi qo'shamiz
        icon = "⚠️" if m["current_stock"] < m["min_stock"] else "✅"
        lines.append(
            f"{icon} <b>{m['name']}</b> — "
            f"<b>{m['current_stock']:.3f} {m['unit']}</b>"
            f" (min: {m['min_stock']:.2f} {m['unit']})"
        )

    await message.answer("\n".join(lines), parse_mode="HTML")


# ─────────────────────────────────────────────────────────────────────────────
# Ogohlantirishlar
# ─────────────────────────────────────────────────────────────────────────────

@router.message(F.text == "⚠️ Ogohlantirishlar")
async def cmd_alerts(message: Message) -> None:
    """Minimal me'yordan past bo'lgan materiallarni ko'rsatadi."""
    low_items = await get_low_stock_materials()

    if not low_items:
        await message.answer(
            "✅ Barcha materiallar yetarli!\nOmborda minimal me'yordan past material yo'q."
        )
        return

    lines = [
        f"<b>⚠️ Ogohlantirish — {len(low_items)} ta material yetishmayapti:</b>\n"
    ]
    for m in low_items:
        shortage = m["min_stock"] - m["current_stock"]
        lines.append(
            f"🔴 <b>{m['name']}</b> — "
            f"{m['current_stock']:.3f} {m['unit']} "
            f"(min: {m['min_stock']:.2f} {m['unit']}, "
            f"yetishmaydi: {shortage:.3f} {m['unit']})"
        )

    await message.answer("\n".join(lines), parse_mode="HTML")
