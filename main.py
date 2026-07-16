import asyncio
import json
import logging
import os
import sys

from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import CommandStart, Command
from aiogram.types import (
    Message, CallbackQuery,
    InlineKeyboardMarkup, InlineKeyboardButton,
    ReplyKeyboardMarkup, KeyboardButton,
    ReplyKeyboardRemove
)
from config import BOT_TOKEN
from agent import get_agent_response
from database import init_db, save_user, save_phone_number, get_user
from keep_alive import start_keep_alive

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    stream=sys.stdout,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# Load services data for keyboards
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SERVICES_PATH = os.path.join(BASE_DIR, "data", "services.json")

try:
    with open(SERVICES_PATH, "r", encoding="utf-8") as f:
        services_data = json.load(f)
except FileNotFoundError:
    services_data = {}

lab_info = services_data.get("laboratoriya_haqida", {})

# Initialize bot and dispatcher
if BOT_TOKEN and BOT_TOKEN != "your_telegram_bot_token_here":
    bot = Bot(token=BOT_TOKEN)
else:
    bot = None
dp = Dispatcher()


# ── Keyboards ──────────────────────────────────────────────

def main_menu_keyboard() -> InlineKeyboardMarkup:
    """Main menu with service categories."""
    buttons = [
        [InlineKeyboardButton(text="🩸 Qon tahlillari", callback_data="cat_qon_tahlillari")],
        [InlineKeyboardButton(text="🧬 Gormon tahlillari", callback_data="cat_gormon_tahlillari")],
        [InlineKeyboardButton(text="🦠 Infektsiya tahlillari", callback_data="cat_infektsiya_tahlillari")],
        [InlineKeyboardButton(text="🧪 Siydik tahlillari", callback_data="cat_siydik_tahlillari")],
        [InlineKeyboardButton(text="🤧 Allergiya tahlillari", callback_data="cat_allergiya_tahlillari")],
        [InlineKeyboardButton(text="🔬 Onkomarkerlar", callback_data="cat_onkomarkerlar")],
        [InlineKeyboardButton(text="📷 Rentgen xizmatlari", callback_data="cat_rentgen_xizmatlari")],
        [InlineKeyboardButton(text="🔊 UZI xizmatlari", callback_data="cat_uzi_xizmatlari")],
        [InlineKeyboardButton(text="💎 Kompleks paketlar", callback_data="cat_kompleks_paketlar")],
        [
            InlineKeyboardButton(text="📍 Manzil", callback_data="info_address"),
            InlineKeyboardButton(text="📞 Bog'lanish", callback_data="info_contact"),
        ],
        [InlineKeyboardButton(text="⏰ Ish vaqti", callback_data="info_hours")],
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def back_to_menu_keyboard() -> InlineKeyboardMarkup:
    """Back to main menu button."""
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="⬅️ Asosiy menyu", callback_data="main_menu")]
    ])


def phone_request_keyboard() -> ReplyKeyboardMarkup:
    """Keyboard to request user's phone number."""
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="📱 Telefon raqamni yuborish", request_contact=True)]
        ],
        resize_keyboard=True,
        one_time_keyboard=True
    )


# ── Handlers ───────────────────────────────────────────────

@dp.message(CommandStart())
async def command_start_handler(message: Message) -> None:
    """Handle /start command — welcome the user and show main menu."""
    user = message.from_user
    save_user(
        user_id=user.id,
        first_name=user.first_name,
        last_name=user.last_name,
        username=user.username
    )

    welcome_text = (
        f"Assalomu alaykum, {user.first_name}! 👋\n\n"
        "Men **Aziza**, laboratoriyamizga xush kelibsiz! 😊\n\n"
        "Tahlillar, rentgen, UZI xizmatlari narxlari va topshirish tartibi haqida "
        "bemalol so'rashingiz mumkin.\n\n"
        "Quyidagi tugmalar orqali kerakli bo'limni tanlang yoki shunchaki yozing 👇"
    )
    await message.answer(welcome_text, reply_markup=main_menu_keyboard(), parse_mode="Markdown")


@dp.message(Command("menu"))
async def command_menu_handler(message: Message) -> None:
    """Handle /menu command — show main menu."""
    await message.answer("📋 Asosiy menyu:", reply_markup=main_menu_keyboard())


@dp.message(Command("help"))
async def command_help_handler(message: Message) -> None:
    """Handle /help command."""
    help_text = (
        "🆘 **Yordam**\n\n"
        "Men sizga quyidagilarda yordam bera olaman:\n\n"
        "🩸 Tahlillar narxlari va tayyorgarlik qoidalari\n"
        "📷 Rentgen xizmatlari\n"
        "🔊 UZI tekshiruvlari\n"
        "💎 Kompleks paketlar\n"
        "📍 Manzil va bog'lanish ma'lumotlari\n\n"
        "**Buyruqlar:**\n"
        "/start - Botni qayta ishga tushirish\n"
        "/menu - Asosiy menyuni ko'rish\n"
        "/help - Yordam\n\n"
        "Yoki shunchaki savolingizni yozing! 😊"
    )
    await message.answer(help_text, parse_mode="Markdown")


# ── Contact handler ────────────────────────────────────────

@dp.message(F.contact)
async def contact_handler(message: Message) -> None:
    """Handle when user shares their phone number."""
    phone = message.contact.phone_number
    save_phone_number(message.from_user.id, phone)
    await message.answer(
        f"✅ Rahmat! Telefon raqamingiz saqlandi: **{phone}**\n\n"
        "Zarur bo'lganda siz bilan bog'lanamiz! 😊",
        reply_markup=ReplyKeyboardRemove(),
        parse_mode="Markdown"
    )


# ── Callback handlers ─────────────────────────────────────

@dp.callback_query(F.data == "main_menu")
async def callback_main_menu(callback: CallbackQuery) -> None:
    """Return to main menu."""
    await callback.message.edit_text(
        "📋 Asosiy menyu — kerakli bo'limni tanlang:",
        reply_markup=main_menu_keyboard()
    )
    await callback.answer()


@dp.callback_query(F.data.startswith("cat_"))
async def callback_category(callback: CallbackQuery) -> None:
    """Show services in a selected category."""
    category_key = callback.data.replace("cat_", "")
    category_names = {
        "qon_tahlillari": "🩸 Qon Tahlillari",
        "gormon_tahlillari": "🧬 Gormon Tahlillari",
        "infektsiya_tahlillari": "🦠 Infektsiya Tahlillari",
        "siydik_tahlillari": "🧪 Siydik Tahlillari",
        "allergiya_tahlillari": "🤧 Allergiya Tahlillari",
        "onkomarkerlar": "🔬 Onkomarkerlar",
        "rentgen_xizmatlari": "📷 Rentgen Xizmatlari",
        "uzi_xizmatlari": "🔊 UZI Xizmatlari",
        "kompleks_paketlar": "💎 Kompleks Paketlar",
    }

    services = services_data.get(category_key, [])
    title = category_names.get(category_key, category_key)

    if not services:
        await callback.message.edit_text(
            "Bu bo'limda hozircha xizmatlar yo'q.",
            reply_markup=back_to_menu_keyboard()
        )
        await callback.answer()
        return

    # Build text listing
    lines = [f"**{title}**\n"]
    for i, svc in enumerate(services, 1):
        name = svc.get("nomi", "")
        price = svc.get("narxi", "")
        prep = svc.get("tayyorgarlik", "")
        duration = svc.get("muddat", "")
        composition = svc.get("tarkibi", "")

        lines.append(f"**{i}. {name}**")
        lines.append(f"   💰 Narxi: {price}")
        if composition:
            lines.append(f"   📦 Tarkibi: {composition}")
        if duration:
            lines.append(f"   ⏱ Muddat: {duration}")
        lines.append(f"   📝 {prep}\n")

    text = "\n".join(lines)

    # Telegram message limit is 4096 chars
    if len(text) > 4000:
        # Split into chunks
        parts = []
        current = ""
        for line in lines:
            if len(current) + len(line) + 1 > 3900:
                parts.append(current)
                current = line
            else:
                current += "\n" + line
        if current:
            parts.append(current)

        # Send first part as edit, rest as new messages
        await callback.message.edit_text(parts[0], parse_mode="Markdown")
        for part in parts[1:]:
            await callback.message.answer(part, parse_mode="Markdown")
        await callback.message.answer(
            "⬆️ Yuqoridagi xizmatlar haqida savollaringiz bo'lsa yozing!",
            reply_markup=back_to_menu_keyboard()
        )
    else:
        await callback.message.edit_text(
            text,
            reply_markup=back_to_menu_keyboard(),
            parse_mode="Markdown"
        )

    await callback.answer()


@dp.callback_query(F.data == "info_address")
async def callback_address(callback: CallbackQuery) -> None:
    """Show laboratory address."""
    moljal = lab_info.get("mo'ljal", '')
    address_text = (
        "📍 **Bizning manzil:**\n\n"
        f"🏥 {lab_info.get('nomi', '')}\n"
        f"📌 {lab_info.get('manzil', '')}\n"
        f"🗺 Mo'ljal: {moljal}\n\n"
        "Sizni kutib qolamiz! 😊"
    )
    await callback.message.edit_text(
        address_text,
        reply_markup=back_to_menu_keyboard(),
        parse_mode="Markdown"
    )
    await callback.answer()


@dp.callback_query(F.data == "info_contact")
async def callback_contact(callback: CallbackQuery) -> None:
    """Show contact information."""
    qoshimcha_tel = lab_info.get("qo'shimcha_telefon", '')
    contact_text = (
        "📞 **Bog'lanish:**\n\n"
        f"📱 Telefon: {lab_info.get('telefon', '')}\n"
        f"📱 Qo'shimcha: {qoshimcha_tel}\n"
        f"✈️ Telegram: {lab_info.get('telegram_kanal', '')}\n\n"
        "Qo'ng'iroq qiling yoki yozing — doim aloqadamiz! 😊"
    )
    await callback.message.edit_text(
        contact_text,
        reply_markup=back_to_menu_keyboard(),
        parse_mode="Markdown"
    )
    await callback.answer()


@dp.callback_query(F.data == "info_hours")
async def callback_hours(callback: CallbackQuery) -> None:
    """Show working hours."""
    ish_vaqti = lab_info.get("ish_vaqti", {})
    hours_text = (
        "⏰ **Ish vaqti:**\n\n"
        f"📅 Dushanba — Shanba: {ish_vaqti.get('dushanba_shanba', '')}\n"
        f"📅 Yakshanba: {ish_vaqti.get('yakshanba', '')}\n\n"
        "⚡ Tahlillarni ertalab och qoringa topshirish tavsiya etiladi.\n"
        "Kutib qolamiz! 🏥"
    )
    await callback.message.edit_text(
        hours_text,
        reply_markup=back_to_menu_keyboard(),
        parse_mode="Markdown"
    )
    await callback.answer()


@dp.callback_query(F.data == "share_phone")
async def callback_share_phone(callback: CallbackQuery) -> None:
    """Prompt user to share phone number."""
    await callback.message.answer(
        "📱 Telefon raqamingizni yuborish uchun quyidagi tugmani bosing:",
        reply_markup=phone_request_keyboard()
    )
    await callback.answer()


# ── Non-text message handlers ──────────────────────────────

@dp.message(F.photo)
async def photo_handler(message: Message) -> None:
    """Handle photo messages."""
    await message.answer(
        "📸 Rahmat rasmingiz uchun! Lekin men hozircha faqat matnli xabarlarga "
        "javob bera olaman.\n\nSavolingizni yozib yuboring! ✍️"
    )


@dp.message(F.voice)
async def voice_handler(message: Message) -> None:
    """Handle voice messages."""
    await message.answer(
        "🎤 Ovozli xabar oldim! Lekin hozircha faqat matnli xabarlarga "
        "javob bera olaman.\n\nSavolingizni yozib yuboring! ✍️"
    )


@dp.message(F.sticker)
async def sticker_handler(message: Message) -> None:
    """Handle sticker messages."""
    await message.answer("😄 Chiroyli stiker! Savollaringiz bo'lsa — yozing! ✍️")


@dp.message(F.video)
async def video_handler(message: Message) -> None:
    """Handle video messages."""
    await message.answer(
        "🎥 Video oldim! Lekin hozircha faqat matnli xabarlarga "
        "javob bera olaman.\n\nSavolingizni yozib yuboring! ✍️"
    )


@dp.message(F.document)
async def document_handler(message: Message) -> None:
    """Handle document messages."""
    await message.answer(
        "📄 Hujjat oldim! Lekin hozircha faqat matnli xabarlarga "
        "javob bera olaman.\n\nSavolingizni yozib yuboring! ✍️"
    )


# ── Main text message handler ─────────────────────────────

@dp.message(F.text)
async def message_handler(message: Message) -> None:
    """Process all text messages through the AI agent."""
    user = message.from_user
    user_text = message.text

    if not user_text:
        return

    # Save/update user info
    save_user(
        user_id=user.id,
        first_name=user.first_name,
        last_name=user.last_name,
        username=user.username
    )

    # Show typing action
    try:
        await bot.send_chat_action(chat_id=message.chat.id, action="typing")
    except Exception as e:
        logger.warning(f"Failed to send typing action: {e}")

    # Get response from AI agent (run in thread to avoid blocking)
    try:
        reply_text = await asyncio.to_thread(get_agent_response, user.id, user_text)
    except Exception as e:
        logger.error(f"Error getting agent response: {e}", exc_info=True)
        reply_text = "Kechirasiz, hozir tizimda nosozlik bor. Iltimos keyinroq urinib ko'ring. 🙏"

    await message.answer(reply_text, parse_mode="Markdown")


# ── Main ───────────────────────────────────────────────────

async def main() -> None:
    if not bot:
        logger.error("BOT_TOKEN is not set. Please update the .env file with your token.")
        return

    # Initialize database
    init_db()

    # Start keep-alive server for Render
    start_keep_alive()

    # Start polling
    logger.info("🚀 Bot ishga tushdi!")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
