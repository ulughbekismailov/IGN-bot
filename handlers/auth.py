"""
handlers/auth.py — Adminlik huquqi so'rash va boshqarish.

Bu routerda CommandStart() handler YO'Q.
/start ni common.py dagi yagona handler boshqaradi.

Bu routerda faqat:
  - req_admin:*       callback — user so'rov yuboradi
  - admin_approve:*   callback — admin qabul qiladi
  - admin_reject:*    callback — admin rad etadi
"""

from aiogram import Router, F, Bot
from aiogram.types import (
    Message,
    CallbackQuery,
    InlineKeyboardMarkup,
)
from aiogram.utils.keyboard import InlineKeyboardBuilder

from database import (
    is_admin,
    add_admin,
    get_user,
    get_all_admins,
)

router = Router()


# ─────────────────────────────────────────────────────────────────────────────
# Klaviaturalar (common.py ham import qiladi)
# ─────────────────────────────────────────────────────────────────────────────

def request_admin_keyboard(user_chat_id: int) -> InlineKeyboardMarkup:
    """User uchun — adminlik so'rash inline tugmasi."""
    builder = InlineKeyboardBuilder()
    builder.button(
        text="🔑 Adminlik huquqini so'rash",
        callback_data=f"req_admin:{user_chat_id}",
    )
    return builder.as_markup()


def approve_reject_keyboard(user_chat_id: int) -> InlineKeyboardMarkup:
    """Admin uchun — qabul / rad etish tugmalari."""
    builder = InlineKeyboardBuilder()
    builder.button(
        text="✅ Qabul qilish",
        callback_data=f"admin_approve:{user_chat_id}",
    )
    builder.button(
        text="❌ Rad etish",
        callback_data=f"admin_reject:{user_chat_id}",
    )
    builder.adjust(2)
    return builder.as_markup()


# ─────────────────────────────────────────────────────────────────────────────
# Callback: user "🔑 Adminlik huquqini so'rash" bosdi
# (Middleware bu callbackni PUBLIC deb o'tkazadi — admin bo'lmasa ham)
# ─────────────────────────────────────────────────────────────────────────────

@router.callback_query(F.data.startswith("req_admin:"))
async def callback_request_admin(callback: CallbackQuery, bot: Bot) -> None:
    """Barcha adminlarga so'rov xabarini yuboradi."""
    user = callback.from_user

    # Allaqachon admin bo'lsa
    if await is_admin(user.id):
        await callback.answer(
            "Siz allaqachon adminsiz! /start bilan menyuni oching.",
            show_alert=True,
        )
        try:
            await callback.message.edit_reply_markup(reply_markup=None)  # type: ignore[union-attr]
        except Exception:
            pass
        return

    # Barcha adminlar (super + oddiy)
    all_admins = await get_all_admins()
    if not all_admins:
        await callback.answer(
            "Tizimda admin topilmadi. Server administratoriga murojaat qiling.",
            show_alert=True,
        )
        return

    username_str = f"@{user.username}" if user.username else "username yo'q"
    request_text = (
        "🔔 <b>Yangi adminlik so'rovi!</b>\n\n"
        f"👤 Ism: <b>{user.full_name}</b>\n"
        f"🆔 Chat ID: <code>{user.id}</code>\n"
        f"📛 Username: {username_str}\n\n"
        "Ushbu foydalanuvchini admin sifatida tasdiqlaysizmi?"
    )

    sent_count = 0
    for admin_row in all_admins:
        try:
            await bot.send_message(
                chat_id=admin_row["chat_id"],
                text=request_text,
                parse_mode="HTML",
                reply_markup=approve_reject_keyboard(user.id),
            )
            sent_count += 1
        except Exception:
            pass  # Admin botni bloklagan yoki o'chirgan bo'lishi mumkin

    if sent_count > 0:
        try:
            await callback.message.edit_text(  # type: ignore[union-attr]
                "✅ <b>So'rovingiz yuborildi!</b>\n\n"
                "Administrator ko'rib chiqib, tez orada javob beradi 🕐",
                parse_mode="HTML",
                reply_markup=None,
            )
        except Exception:
            pass
    else:
        try:
            await callback.message.edit_text(  # type: ignore[union-attr]
                "⚠️ So'rov yuborib bo'lmadi.\n"
                "Admin bilan to'g'ridan-to'g'ri bog'laning.",
                reply_markup=None,
            )
        except Exception:
            pass

    await callback.answer()


# ─────────────────────────────────────────────────────────────────────────────
# Callback: admin "✅ Qabul qilish" bosdi
# ─────────────────────────────────────────────────────────────────────────────

@router.callback_query(F.data.startswith("admin_approve:"))
async def callback_approve_admin(callback: CallbackQuery, bot: Bot) -> None:
    """Foydalanuvchini adminga qo'shadi va unga xabar yuboradi."""
    # callback.data = "admin_approve:123456789"
    target_chat_id = int(callback.data.split(":")[1])  # type: ignore[union-attr]

    # Allaqachon admin bo'lsa
    if await is_admin(target_chat_id):
        await callback.answer(
            "Bu foydalanuvchi allaqachon admin.",
            show_alert=True,
        )
        try:
            await callback.message.edit_reply_markup(reply_markup=None)  # type: ignore[union-attr]
        except Exception:
            pass
        return

    # Bazadan user ma'lumotlarini olish
    user_row = await get_user(target_chat_id)
    full_name = user_row["full_name"] if user_row else f"ID:{target_chat_id}"
    username  = user_row["username"]  if user_row else None
    uname_str = f"@{username}" if username else "username yo'q"

    # Adminga qo'shish
    await add_admin(target_chat_id, full_name, username)

    # So'rov xabarini yangilash
    try:
        await callback.message.edit_text(  # type: ignore[union-attr]
            f"✅ <b>{full_name}</b> ({uname_str})\n"
            f"<code>{target_chat_id}</code> — admin sifatida qo'shildi.",
            parse_mode="HTML",
            reply_markup=None,
        )
    except Exception:
        pass

    # Yangi adminga xabar
    try:
        await bot.send_message(
            chat_id=target_chat_id,
            text=(
                "🎉 <b>Tabriklaymiz!</b>\n\n"
                "Siz administrator sifatida tasdiqlandi!\n\n"
                "Endi /start buyrug'ini yuboring 👇"
            ),
            parse_mode="HTML",
        )
    except Exception:
        pass

    await callback.answer("Admin qo'shildi!")


# ─────────────────────────────────────────────────────────────────────────────
# Callback: admin "❌ Rad etish" bosdi
# ─────────────────────────────────────────────────────────────────────────────

@router.callback_query(F.data.startswith("admin_reject:"))
async def callback_reject_admin(callback: CallbackQuery, bot: Bot) -> None:
    """So'rovni rad etadi va foydalanuvchiga xabar yuboradi."""
    target_chat_id = int(callback.data.split(":")[1])  # type: ignore[union-attr]

    user_row  = await get_user(target_chat_id)
    full_name = user_row["full_name"] if user_row else f"ID:{target_chat_id}"
    username  = user_row["username"]  if user_row else None
    uname_str = f"@{username}" if username else "username yo'q"

    # So'rov xabarini yangilash
    try:
        await callback.message.edit_text(  # type: ignore[union-attr]
            f"❌ <b>{full_name}</b> ({uname_str})\n"
            f"<code>{target_chat_id}</code> — so'rovi rad etildi.",
            parse_mode="HTML",
            reply_markup=None,
        )
    except Exception:
        pass

    # Userga xabar
    try:
        await bot.send_message(
            chat_id=target_chat_id,
            text=(
                "❌ <b>So'rovingiz rad etildi.</b>\n\n"
                "Afsuski, adminlik huquqi berilmadi.\n"
                "Qo'shimcha ma'lumot uchun administrator bilan bog'laning."
            ),
            parse_mode="HTML",
        )
    except Exception:
        pass

    await callback.answer("So'rov rad etildi.")
