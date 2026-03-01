import asyncio
from telegram import Update
from telegram.constants import ChatAction
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    filters,
    ContextTypes,
)

from config import TELEGRAM_TOKEN, ALLOWED_USER_IDS
from llm import generate
from prompt_builder import build_prompt
from tools import extract_tool_call, execute_tool
from database import add_message, trim_history
from scheduler import init_scheduler, shutdown_scheduler
from utils import logger


def _is_authorized(user_id: int) -> bool:
    if not ALLOWED_USER_IDS:
        return True
    return user_id in ALLOWED_USER_IDS


async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not _is_authorized(update.effective_user.id):
        await update.message.reply_text("⛔ Доступ заборонено.")
        return
    await update.message.reply_text(
        "Привіт! 👋 Я твій локальний AI-асистент.\n"
        "Можу відповідати на питання, створювати нагадування, "
        "запам'ятовувати інформацію та працювати з файлами.\n\n"
        "Просто напиши мені! 🇺🇦"
    )


async def cmd_tasks(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not _is_authorized(update.effective_user.id):
        return
    from tools import _handle_list_tasks
    result = _handle_list_tasks(update.effective_user.id)
    await update.message.reply_text(result)


async def cmd_help(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not _is_authorized(update.effective_user.id):
        return
    await update.message.reply_text(
        "📖 Що я вмію:\n\n"
        "• Відповідати на питання\n"
        "• Створювати нагадування — «нагадай завтра о 10 купити молоко»\n"
        "• Показати завдання — /tasks\n"
        "• Запам'ятовувати — «запам'ятай: мій день народження 15 липня»\n"
        "• Згадувати — «що ти знаєш про мій день народження?»\n"
        "• Створювати файли — «створи файл notes.txt з текстом ...»\n"
        "• Читати файли — «прочитай файл notes.txt»\n"
    )


# Semaphore to limit concurrent LLM calls (avoid OOM on low-RAM devices)
_llm_semaphore = asyncio.Semaphore(1)


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if not _is_authorized(user.id):
        await update.message.reply_text("⛔ Доступ заборонено.")
        return

    user_text = (update.message.text or "").strip()
    if not user_text:
        return

    logger.info("Message from %s (%d): %s", user.first_name, user.id, user_text[:100])

    # Save user message
    add_message(user.id, "user", user_text)

    # Show typing indicator
    typing_task = asyncio.create_task(_keep_typing(update))

    try:
        async with _llm_semaphore:
            prompt = build_prompt(user.id, user_text)
            response = await generate(prompt)
    finally:
        typing_task.cancel()
        try:
            await typing_task
        except asyncio.CancelledError:
            pass

    if not response:
        response = "Вибач, не зміг сформувати відповідь. Спробуй ще раз."

    # Check for tool call
    tool_call = extract_tool_call(response)
    if tool_call:
        tool_result = execute_tool(user.id, tool_call)
        add_message(user.id, "assistant", tool_result)
        await _safe_reply(update, tool_result)
    else:
        add_message(user.id, "assistant", response)
        await _safe_reply(update, response)

    # Periodic trim
    trim_history(user.id, keep=40)


async def _keep_typing(update: Update):
    """Send typing action every 4 seconds until cancelled."""
    try:
        while True:
            await update.message.chat.send_action(ChatAction.TYPING)
            await asyncio.sleep(4)
    except asyncio.CancelledError:
        pass


async def _safe_reply(update: Update, text: str):
    """Send reply, splitting if too long for Telegram."""
    max_len = 4096
    if len(text) <= max_len:
        await update.message.reply_text(text)
        return
    # Split into chunks
    for i in range(0, len(text), max_len):
        chunk = text[i : i + max_len]
        await update.message.reply_text(chunk)
        if i + max_len < len(text):
            await asyncio.sleep(0.3)


async def _send_message(user_id: int, text: str):
    """Send a message to a user by ID (used by scheduler)."""
    bot = _application.bot
    await bot.send_message(chat_id=user_id, text=text)


_application: Application = None


def run_bot():
    global _application

    if not TELEGRAM_TOKEN:
        logger.error("TELEGRAM_TOKEN is not set in .env")
        raise SystemExit("TELEGRAM_TOKEN is required")

    _application = (
        Application.builder()
        .token(TELEGRAM_TOKEN)
        .concurrent_updates(False)
        .build()
    )

    _application.add_handler(CommandHandler("start", cmd_start))
    _application.add_handler(CommandHandler("help", cmd_help))
    _application.add_handler(CommandHandler("tasks", cmd_tasks))
    _application.add_handler(
        MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message)
    )

    # Initialize scheduler
    init_scheduler(_send_message)

    logger.info("Bot starting...")
    _application.run_polling(drop_pending_updates=True)

    shutdown_scheduler()
