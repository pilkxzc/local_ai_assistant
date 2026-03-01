import asyncio
import subprocess
import shlex
from config import (
    LLAMA_CPP_PATH,
    MODEL_PATH,
    CTX_SIZE,
    N_THREADS,
    MAX_TOKENS,
    TEMPERATURE,
    TOP_P,
    TOP_K,
    REPEAT_PENALTY,
)
from utils import logger


async def generate(prompt: str) -> str:
    """Run llama.cpp inference in a subprocess and return generated text."""

    cmd = [
        LLAMA_CPP_PATH,
        "-m", MODEL_PATH,
        "-c", str(CTX_SIZE),
        "-t", str(N_THREADS),
        "-n", str(MAX_TOKENS),
        "--temp", str(TEMPERATURE),
        "--top-p", str(TOP_P),
        "--top-k", str(TOP_K),
        "--repeat-penalty", str(REPEAT_PENALTY),
        "-p", prompt,
        "--no-display-prompt",
        "--log-disable",
    ]

    logger.info("LLM inference started (prompt length: %d chars)", len(prompt))

    try:
        proc = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            limit=1024 * 1024,
        )

        try:
            stdout, stderr = await asyncio.wait_for(
                proc.communicate(), timeout=300
            )
        except asyncio.TimeoutError:
            proc.kill()
            await proc.wait()
            logger.error("LLM inference timed out (300s)")
            return "Вибач, я занадто довго думав. Спробуй ще раз."

        output = stdout.decode("utf-8", errors="replace").strip()

        if proc.returncode != 0:
            err = stderr.decode("utf-8", errors="replace")[:500]
            logger.error("LLM process error (code %d): %s", proc.returncode, err)
            if not output:
                return "Виникла помилка при генерації відповіді. Спробуй ще раз."

        # Clean up common artifacts
        output = _clean_output(output)

        logger.info("LLM inference done (%d chars output)", len(output))
        return output

    except FileNotFoundError:
        logger.error("llama.cpp binary not found at %s", LLAMA_CPP_PATH)
        return (
            "Модель не знайдено. Переконайся, що llama.cpp "
            "скомпільовано та шлях у .env вказано правильно."
        )
    except Exception as e:
        logger.exception("LLM unexpected error")
        return f"Несподівана помилка: {e}"


def _clean_output(text: str) -> str:
    """Remove common LLM output artifacts."""
    # Remove trailing User: continuation or similar
    for stop in ["User:", "### User:", "\nUser ", "\n### System:"]:
        idx = text.find(stop)
        if idx > 0:
            text = text[:idx]

    # Strip whitespace
    text = text.strip()

    # Remove leading "Assistant:" if model echoed it
    for prefix in ["Assistant:", "assistant:"]:
        if text.startswith(prefix):
            text = text[len(prefix):].strip()

    return text
