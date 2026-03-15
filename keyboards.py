"""
keyboards.py — Barcha klaviaturalar shu yerda.
"""

from aiogram.types import (
    ReplyKeyboardMarkup,
    KeyboardButton,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
)
from aiogram.utils.keyboard import ReplyKeyboardBuilder, InlineKeyboardBuilder


# ─────────────────────────────────────────────────────────────────────────────
# Asosiy menyu (Reply keyboard)
# ─────────────────────────────────────────────────────────────────────────────

def main_menu() -> ReplyKeyboardMarkup:
    """Administrator uchun asosiy menyu tugmalari."""
    builder = ReplyKeyboardBuilder()
    builder.row(
        KeyboardButton(text="➕ Xomashyo qo'shish"),
        KeyboardButton(text="📋 Xomashyolar ro'yxati"),
    )
    builder.row(
        KeyboardButton(text="➕ Retsept qo'shish"),
        KeyboardButton(text="📋 Retseptlar ro'yxati"),
    )
    builder.row(
        KeyboardButton(text="⚙️ Ishlab chiqarish"),
        KeyboardButton(text="📦 Ombor qoldig'i"),
    )
    builder.row(
        KeyboardButton(text="⚠️ Ogohlantirishlar"),
    )
    return builder.as_markup(resize_keyboard=True)


def cancel_keyboard() -> ReplyKeyboardMarkup:
    """Jarayonni bekor qilish tugmasi."""
    builder = ReplyKeyboardBuilder()
    builder.add(KeyboardButton(text="❌ Bekor qilish"))
    return builder.as_markup(resize_keyboard=True)


# ─────────────────────────────────────────────────────────────────────────────
# Inline keyboard: dorilar ro'yxati (ishlab chiqarish uchun)
# ─────────────────────────────────────────────────────────────────────────────

def products_inline_keyboard(products: list) -> InlineKeyboardMarkup:
    """
    Dorilar ro'yxatini inline tugmalar sifatida ko'rsatadi.
    products — get_all_products() dan qaytgan Row ob'ektlari ro'yxati.
    """
    builder = InlineKeyboardBuilder()
    for p in products:
        builder.button(
            text=p["name"],
            callback_data=f"produce_product:{p['id']}",
        )
    builder.adjust(2)  # 2 ustunli grid
    return builder.as_markup()
