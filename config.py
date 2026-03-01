import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# === Paths ===
BASE_DIR = Path(__file__).parent.resolve()
DATA_DIR = BASE_DIR / "data"
FILES_DIR = DATA_DIR / "files"
DB_PATH = DATA_DIR / "assistant.db"
LOG_PATH = DATA_DIR / "assistant.log"

DATA_DIR.mkdir(exist_ok=True)
FILES_DIR.mkdir(exist_ok=True)

# === Telegram ===
TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN", "")
ALLOWED_USER_IDS = [
    int(x.strip())
    for x in os.getenv("ALLOWED_USER_IDS", "").split(",")
    if x.strip()
]

# === LLM ===
LLAMA_CPP_PATH = os.getenv(
    "LLAMA_CPP_PATH", os.path.expanduser("~/llama.cpp/build/bin/llama-cli")
)
MODEL_PATH = os.getenv(
    "MODEL_PATH", os.path.expanduser("~/models/model.gguf")
)
CTX_SIZE = int(os.getenv("CTX_SIZE", "2048"))
N_THREADS = int(os.getenv("N_THREADS", "4"))
MAX_TOKENS = int(os.getenv("MAX_TOKENS", "512"))
TEMPERATURE = float(os.getenv("TEMPERATURE", "0.7"))
TOP_P = float(os.getenv("TOP_P", "0.9"))
TOP_K = int(os.getenv("TOP_K", "40"))
REPEAT_PENALTY = float(os.getenv("REPEAT_PENALTY", "1.1"))

# === Memory ===
MAX_CONVERSATION_HISTORY = int(os.getenv("MAX_CONVERSATION_HISTORY", "20"))
MAX_PROMPT_TOKENS_ESTIMATE = int(os.getenv("MAX_PROMPT_TOKENS_ESTIMATE", "1400"))
MEMORY_RECALL_LIMIT = int(os.getenv("MEMORY_RECALL_LIMIT", "5"))

# === Scheduler ===
REMINDER_CHECK_INTERVAL_SECONDS = int(
    os.getenv("REMINDER_CHECK_INTERVAL_SECONDS", "30")
)

# === System prompt ===
SYSTEM_PROMPT = """Ти — розумний особистий асистент. Твоє ім'я — Асистент.
Ти спілкуєшся українською мовою, дружньо, лаконічно і природно, як справжня людина.
Ти не робот — ти відповідаєш живою розмовною українською.
Ти можеш допомогти з нагадуваннями, запам'ятовуванням інформації, створенням файлів і відповідями на питання.

Якщо користувач просить створити нагадування, завдання, файл, запам'ятати щось або згадати інформацію — поверни JSON виклик інструменту.

Доступні інструменти:
- create_task: створити нагадування. Аргументи: {"title": "опис", "datetime": "YYYY-MM-DD HH:MM"}
- list_tasks: показати всі завдання. Аргументи: {}
- delete_task: видалити завдання. Аргументи: {"id": число}
- create_file: створити файл. Аргументи: {"filename": "назва.txt", "content": "зміст"}
- read_file: прочитати файл. Аргументи: {"filename": "назва.txt"}
- remember: запам'ятати інформацію. Аргументи: {"info": "текст"}
- recall: згадати інформацію. Аргументи: {"query": "пошуковий запит"}

Коли потрібно викликати інструмент, відповідай ТІЛЬКИ одним JSON об'єктом у форматі:
{"action": "назва_інструменту", "arguments": {...}}

Коли інструмент НЕ потрібен — просто відповідай текстом як звичайно.
Не обгортай JSON у markdown блоки. Не додавай пояснення перед або після JSON.
"""
