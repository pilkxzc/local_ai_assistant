import asyncio
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from database import get_pending_reminders, mark_notified
from config import REMINDER_CHECK_INTERVAL_SECONDS
from utils import logger

_scheduler: AsyncIOScheduler | None = None
_bot_send_func = None


def init_scheduler(send_func):
    """Initialize the scheduler with a coroutine send_func(user_id, text)."""
    global _scheduler, _bot_send_func
    _bot_send_func = send_func

    _scheduler = AsyncIOScheduler(timezone="Europe/Kyiv")
    _scheduler.add_job(
        _check_reminders,
        "interval",
        seconds=REMINDER_CHECK_INTERVAL_SECONDS,
        id="reminder_check",
        replace_existing=True,
    )
    _scheduler.start()
    logger.info(
        "Scheduler started (interval=%ds)", REMINDER_CHECK_INTERVAL_SECONDS
    )


async def _check_reminders():
    try:
        pending = get_pending_reminders()
        for task in pending:
            user_id = task["user_id"]
            title = task["title"]
            due = task["due_at"]
            text = f"🔔 Нагадування: {title}\n⏰ {due}"
            logger.info("Sending reminder #%d to user %d", task["id"], user_id)
            try:
                await _bot_send_func(user_id, text)
                mark_notified(task["id"])
            except Exception as e:
                logger.error("Failed to send reminder #%d: %s", task["id"], e)
    except Exception as e:
        logger.exception("Reminder check error: %s", e)


def shutdown_scheduler():
    global _scheduler
    if _scheduler and _scheduler.running:
        _scheduler.shutdown(wait=False)
        logger.info("Scheduler stopped")
