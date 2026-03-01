# Local AI Assistant for Termux

Автономний AI Telegram-асистент, що працює повністю локально на Android через Termux.
Використовує llama.cpp з GGUF моделями, без хмарних API.

---

## Встановлення в Termux

### 1. Базові пакети

```bash
pkg update && pkg upgrade -y
pkg install -y python git cmake make clang wget
pip install --upgrade pip
```

### 2. Клонування проекту

```bash
cd ~
git clone <your-repo-url> local_ai_assistant
cd local_ai_assistant
pip install -r requirements.txt
```

### 3. Компіляція llama.cpp

```bash
cd ~
git clone https://github.com/ggerganov/llama.cpp
cd llama.cpp
mkdir build && cd build
cmake .. \
  -DCMAKE_BUILD_TYPE=Release \
  -DGGML_NATIVE=ON \
  -DLLAMA_BUILD_SERVER=OFF
make -j$(nproc)
```

Бінарний файл буде за шляхом: `~/llama.cpp/build/bin/llama-cli`

### 4. Завантаження моделі

Рекомендовані моделі для 4GB RAM:

| Модель | Розмір | RAM | Якість |
|--------|--------|-----|--------|
| Qwen2.5-1.5B-Instruct-Q4_K_M | ~1.0 GB | ~1.5 GB | Базова |
| Qwen2.5-3B-Instruct-Q4_K_M | ~1.8 GB | ~2.5 GB | Добра |
| gemma-2-2b-it-Q4_K_M | ~1.4 GB | ~2.0 GB | Добра |
| Phi-3.5-mini-instruct-Q4_K_M | ~2.2 GB | ~3.0 GB | Найкраща |

```bash
mkdir -p ~/models
cd ~/models

# Приклад: Qwen2.5-1.5B (найлегша, добре розуміє українську)
wget https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF/resolve/main/qwen2.5-1.5b-instruct-q4_k_m.gguf \
  -O model.gguf

# Або Qwen2.5-3B (краща якість, якщо вистачає RAM)
# wget https://huggingface.co/Qwen/Qwen2.5-3B-Instruct-GGUF/resolve/main/qwen2.5-3b-instruct-q4_k_m.gguf \
#   -O model.gguf
```

### 5. Налаштування

```bash
cd ~/local_ai_assistant
cp .env.example .env
nano .env
```

Вкажи свій `TELEGRAM_TOKEN` (отримай у [@BotFather](https://t.me/BotFather)).
Вкажи свій Telegram `user_id` в `ALLOWED_USER_IDS` (отримай у [@userinfobot](https://t.me/userinfobot)).

### 6. Тест моделі

```bash
~/llama.cpp/build/bin/llama-cli \
  -m ~/models/model.gguf \
  -c 512 -n 64 -t 4 \
  -p "Привіт! Як справи?" \
  --no-display-prompt
```

### 7. Запуск

```bash
cd ~/local_ai_assistant
python main.py
```

---

## Запуск у фоні

### Через tmux (рекомендовано)

```bash
pkg install tmux
tmux new -s assistant
cd ~/local_ai_assistant && python main.py
# Ctrl+B, потім D — відключитися від сесії
# tmux attach -t assistant — повернутися
```

### Через nohup

```bash
cd ~/local_ai_assistant
nohup python main.py > /dev/null 2>&1 &
```

### Через Termux:Boot (автозапуск)

1. Встанови Termux:Boot з F-Droid
2. Створи скрипт:

```bash
mkdir -p ~/.termux/boot
cat > ~/.termux/boot/start_assistant.sh << 'SCRIPT'
#!/data/data/com.termux/files/usr/bin/bash
termux-wake-lock
cd ~/local_ai_assistant
python main.py >> ~/local_ai_assistant/data/assistant.log 2>&1 &
SCRIPT
chmod +x ~/.termux/boot/start_assistant.sh
```

3. Відкрий Termux:Boot один раз, дозволь автозапуск

---

## Оптимізація RAM

Якщо модель не вміщується:

```bash
# У .env зменши контекст:
CTX_SIZE=1024
MAX_TOKENS=256

# Використай менше потоків:
N_THREADS=2

# Скористайся меншою моделлю або більш агресивним квантуванням (Q3_K_S, Q2_K)
```

---

## Команди бота

- `/start` — Привітання
- `/help` — Довідка
- `/tasks` — Список завдань

Приклади повідомлень:
- «Нагадай мені завтра о 9 ранку зателефонувати лікарю»
- «Запам'ятай: пароль від WiFi — sunshine123»
- «Що ти знаєш про WiFi?»
- «Створи файл список.txt зі списком покупок»
- «Покажи мої завдання»
- «Видали завдання #3»
