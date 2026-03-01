from database import save_memory, recall_memory
from config import MEMORY_RECALL_LIMIT
from utils import logger


def remember(user_id: int, info: str) -> str:
    info = info.strip()
    if not info:
        return "Нічого не передано для запам'ятовування."
    save_memory(user_id, info)
    logger.info("Memory saved for user %d: %s", user_id, info[:80])
    return f"Запам'ятав: {info}"


def recall(user_id: int, query: str) -> str:
    query = query.strip()
    if not query:
        return "Не вказано, що саме згадати."
    results = recall_memory(user_id, query, limit=MEMORY_RECALL_LIMIT)
    if not results:
        return "Нічого не знайшов у пам'яті за цим запитом."
    lines = "\n".join(f"• {r}" for r in results)
    return f"Ось що я пам'ятаю:\n{lines}"
