import json
import re
from datetime import datetime
from pathlib import Path

import database as db
from memory import remember, recall
from config import FILES_DIR
from utils import logger, sanitize_filename, parse_ukrainian_datetime


TOOL_REGISTRY = {
    "create_task",
    "list_tasks",
    "delete_task",
    "create_file",
    "read_file",
    "remember",
    "recall",
}


def extract_tool_call(text: str) -> dict | None:
    """Try to extract a JSON tool call from LLM output."""
    text = text.strip()

    # Remove markdown fences if present
    text = re.sub(r"^```(?:json)?\s*", "", text)
    text = re.sub(r"\s*```$", "", text)
    text = text.strip()

    # Try direct parse
    obj = _try_parse(text)
    if obj and _is_valid_tool(obj):
        return obj

    # Try to find JSON object in the text
    for m in re.finditer(r"\{[^{}]*\}", text):
        obj = _try_parse(m.group())
        if obj and _is_valid_tool(obj):
            return obj

    # Try nested braces
    depth = 0
    start = None
    for i, ch in enumerate(text):
        if ch == "{":
            if depth == 0:
                start = i
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0 and start is not None:
                obj = _try_parse(text[start : i + 1])
                if obj and _is_valid_tool(obj):
                    return obj
                start = None

    return None


def _try_parse(s: str) -> dict | None:
    try:
        obj = json.loads(s)
        if isinstance(obj, dict):
            return obj
    except (json.JSONDecodeError, ValueError):
        pass
    return None


def _is_valid_tool(obj: dict) -> bool:
    action = obj.get("action")
    return action in TOOL_REGISTRY


def execute_tool(user_id: int, tool_call: dict) -> str:
    action = tool_call.get("action", "")
    args = tool_call.get("arguments", {})
    if not isinstance(args, dict):
        args = {}

    logger.info("Executing tool: %s args=%s user=%d", action, args, user_id)

    try:
        if action == "create_task":
            return _handle_create_task(user_id, args)
        elif action == "list_tasks":
            return _handle_list_tasks(user_id)
        elif action == "delete_task":
            return _handle_delete_task(user_id, args)
        elif action == "create_file":
            return _handle_create_file(args)
        elif action == "read_file":
            return _handle_read_file(args)
        elif action == "remember":
            return remember(user_id, args.get("info", ""))
        elif action == "recall":
            return recall(user_id, args.get("query", ""))
        else:
            return f"Невідомий інструмент: {action}"
    except Exception as e:
        logger.exception("Tool execution error: %s", action)
        return f"Помилка при виконанні {action}: {e}"


def _handle_create_task(user_id: int, args: dict) -> str:
    title = args.get("title", "").strip()
    dt_str = args.get("datetime", "").strip()
    if not title:
        return "Не вказано назву завдання."

    # Try direct ISO format first
    due_dt = None
    if dt_str:
        try:
            due_dt = datetime.strptime(dt_str, "%Y-%m-%d %H:%M")
        except ValueError:
            due_dt = parse_ukrainian_datetime(dt_str)

    if due_dt is None:
        due_dt = parse_ukrainian_datetime(title)

    if due_dt is None:
        return "Не вдалося розпізнати дату і час. Вкажи у форматі YYYY-MM-DD HH:MM або словами."

    due_str = due_dt.strftime("%Y-%m-%d %H:%M")
    task_id = db.create_task(user_id, title, due_str)
    return (
        f"Нагадування створено (#{task_id}):\n"
        f"📌 {title}\n"
        f"⏰ {due_dt.strftime('%d.%m.%Y о %H:%M')}"
    )


def _handle_list_tasks(user_id: int) -> str:
    tasks = db.list_tasks(user_id)
    if not tasks:
        return "У тебе немає активних завдань."
    lines = []
    for t in tasks:
        status = "✅" if t["notified"] else "⏳"
        try:
            dt = datetime.strptime(t["due_at"], "%Y-%m-%d %H:%M")
            dt_fmt = dt.strftime("%d.%m.%Y %H:%M")
        except ValueError:
            dt_fmt = t["due_at"]
        lines.append(f"{status} #{t['id']} — {t['title']} ({dt_fmt})")
    return "Твої завдання:\n" + "\n".join(lines)


def _handle_delete_task(user_id: int, args: dict) -> str:
    task_id = args.get("id")
    if task_id is None:
        return "Не вказано ID завдання для видалення."
    try:
        task_id = int(task_id)
    except (ValueError, TypeError):
        return "ID завдання має бути числом."
    ok = db.delete_task(task_id, user_id)
    if ok:
        return f"Завдання #{task_id} видалено."
    return f"Завдання #{task_id} не знайдено."


def _handle_create_file(args: dict) -> str:
    filename = sanitize_filename(args.get("filename", ""))
    content = args.get("content", "")
    if not filename:
        return "Не вказано ім'я файлу."
    path = FILES_DIR / filename
    path.write_text(content, encoding="utf-8")
    return f"Файл створено: {filename} ({len(content)} символів)"


def _handle_read_file(args: dict) -> str:
    filename = sanitize_filename(args.get("filename", ""))
    if not filename:
        return "Не вказано ім'я файлу."
    path = FILES_DIR / filename
    if not path.exists():
        return f"Файл {filename} не знайдено."
    content = path.read_text(encoding="utf-8")
    if len(content) > 2000:
        content = content[:2000] + "\n... (обрізано)"
    return f"Вміст файлу {filename}:\n{content}"
