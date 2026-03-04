import os
import time
from dotenv import load_dotenv

from telegram import (
    Update,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
)
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    ContextTypes,
    filters,
)

# ---------------- LOAD ENV ----------------
load_dotenv()

TOKEN = os.getenv("BOT_TOKEN")
CHANNEL_ID = int(os.getenv("CHANNEL_ID"))
ADMIN_IDS = [int(x) for x in os.getenv("ADMIN_IDS").split(",")]

# ---------------- USER STATES ----------------
WAITING_SCREENSHOT = set()
PENDING_APPROVAL = {}

# ---------------- BANK ACCOUNTS ----------------
BANK_ACCOUNTS = [
    {
        "bank": "Commercial Bank of Ethiopia",
        "name": "Nuhamin Teferi",
        "number": "1000123456789",
    },
    {
        "bank": "Awash Bank",
        "name": "Nuhamin Teferi",
        "number": "2000987654321",
    },
    {
        "bank": "Dashen Bank",
        "name": "Nuhamin Teferi",
        "number": "2000987654321",
    },
    {
        "bank": "Telebirr",
        "name": "Nuhamin Teferi",
        "number": "0912345678",
    },
]

# ---------------- START ----------------
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("Buy Full Album 💿", callback_data="buy_album")]
    ])

    await update.message.reply_text(
        "🎵 Welcome!\nይህ የዘማሪት ኑሀሚን ተፈሪ ሰንዱቅ መግዣ Bot ነው።\nChoose a service:",
        reply_markup=keyboard
    )

# ---------------- MENU BUTTONS ----------------
async def menu_buttons(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    if query.data == "buy_album":
        keyboard = InlineKeyboardMarkup([
            [InlineKeyboardButton("Send Screenshot 📸", callback_data="send_ss")]
        ])

        # ----------- TOP INFORMATION TEXT -----------
        bank_text = (
            "💳 *Payment Instructions*\n\n"
             "ሙሉ አልበሙን ብ 200 ብር በመግዛት ከስር በተቀመጡት የባንክ አማራጮች በማስገባት የደረሰኙን ፎቶ ቀጥሎ ይላኩ\n"
            "Please transfer the album payment to one of the accounts below.\n"
            "After payment, send a clear screenshot.\n\n"
            "⚠️ Make sure the name matches exactly.\n\n"
            "━━━━━━━━━━━━━━━\n\n"
        )

        # ----------- BANK LIST -----------
        for acc in BANK_ACCOUNTS:
            bank_text += (
                f"🏦 *{acc['bank']}*\n"
                f"👤 Name: {acc['name']}\n"
                f"🔢 Account Number:\n"
                f"`{acc['number']}`\n\n"
            )

        bank_text += (
            "━━━━━━━━━━━━━━━\n"
            "After payment, press the button below and send your screenshot."
        )

        await query.edit_message_text(
            bank_text,
            reply_markup=keyboard,
            parse_mode="Markdown"
        )

    elif query.data == "send_ss":
        WAITING_SCREENSHOT.add(query.from_user.id)
        await query.edit_message_text("📸 Please send your payment screenshot now.")

# ---------------- HANDLE PHOTO ----------------
async def handle_photo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user

    if user.id not in WAITING_SCREENSHOT:
        return

    WAITING_SCREENSHOT.remove(user.id)
    PENDING_APPROVAL[user.id] = True

    photo_id = update.message.photo[-1].file_id

    keyboard = InlineKeyboardMarkup([
        [
            InlineKeyboardButton("Approve ✅", callback_data=f"approve:{user.id}"),
            InlineKeyboardButton("Reject ❌", callback_data=f"reject:{user.id}")
        ]
    ])

    caption = f"💳 Payment Screenshot\n\nUser: {user.full_name}\nUser ID: {user.id}"

    for admin in ADMIN_IDS:
        await context.bot.send_photo(
            admin,
            photo=photo_id,
            caption=caption,
            reply_markup=keyboard
        )

    await update.message.reply_text("✅ Screenshot sent for admin approval.")

# ---------------- ADMIN BUTTONS ----------------
async def admin_buttons(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    action, user_id = query.data.split(":")
    user_id = int(user_id)

    if user_id not in PENDING_APPROVAL:
        await query.edit_message_caption("Already processed.")
        return

    del PENDING_APPROVAL[user_id]

    if action == "approve":
        link = await context.bot.create_chat_invite_link(
            chat_id=CHANNEL_ID,
            member_limit=1,
            expire_date=int(time.time()) + 600
        )

        await context.bot.send_message(
            user_id,
            f"✅ Payment approved!\n\nJoin here:\n{link.invite_link}"
        )

        await query.edit_message_caption("✅ Approved")

    else:
        await context.bot.send_message(
            user_id,
            "❌ Payment rejected. Please contact admin if needed."
        )

        await query.edit_message_caption("❌ Rejected")

# ---------------- MAIN ----------------
def main():
    app = ApplicationBuilder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(menu_buttons, pattern="^(buy_album|send_ss)$"))
    app.add_handler(MessageHandler(filters.PHOTO, handle_photo))
    app.add_handler(CallbackQueryHandler(admin_buttons, pattern="^(approve|reject):"))

    print("Bot running...")
    app.run_polling()

if __name__ == "__main__":
    main()