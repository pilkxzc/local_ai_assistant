from datetime import datetime
from database import get_history, recall_memory
from config import (
    SYSTEM_PROMPT,
    MAX_CONVERSATION_HISTORY,
    MAX_PROMPT_TOKENS_ESTIMATE,
    MEMORY_RECALL_LIMIT,
)
from utils import estimate_tokens


def build_prompt(user_id: int, user_message: str) -> str:
    """Build a token-aware prompt with system instructions, memory context,
    conversation history, and the current user message."""

    now = datetime.now()
    time_context = (
        f"Зараз: {now.strftime('%A, %d.%m.%Y %H:%M')}. "
        f"День тижня: {_weekday_uk(now.weekday())}."
    )

    parts = []
    parts.append(f"### System:\n{SYSTEM_PROMPT.strip()}\n{time_context}\n")

    budget = MAX_PROMPT_TOKENS_ESTIMATE
    budget -= estimate_tokens(parts[0])

    # Relevant long-term memory
    keywords = user_message.split()[:5]
    query = " ".join(keywords)
    memories = recall_memory(user_id, query, limit=MEMORY_RECALL_LIMIT)
    if memories:
        mem_text = "\n".join(f"- {m}" for m in memories)
        mem_block = f"### Пам'ять:\n{mem_text}\n"
        mem_cost = estimate_tokens(mem_block)
        if mem_cost < budget * 0.2:
            parts.append(mem_block)
            budget -= mem_cost

    # Conversation history — most recent, fitted to budget
    history = get_history(user_id, limit=MAX_CONVERSATION_HISTORY)
    hist_lines = []
    for msg in reversed(history):
        role = "User" if msg["role"] == "user" else "Assistant"
        line = f"{role}: {msg['content']}"
        cost = estimate_tokens(line)
        if cost > budget:
            break
        hist_lines.insert(0, line)
        budget -= cost

    if hist_lines:
        parts.append("### Діалог:\n" + "\n".join(hist_lines) + "\n")

    parts.append(f"User: {user_message}\nAssistant:")

    return "\n".join(parts)


_WEEKDAYS_UK = [
    "Понеділок", "Вівторок", "Середа", "Четвер",
    "П'ятниця", "Субота", "Неділя",
]


def _weekday_uk(wd: int) -> str:
    return _WEEKDAYS_UK[wd] if 0 <= wd < 7 else ""
