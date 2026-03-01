import logging
import re
from datetime import datetime, timedelta
from config import LOG_PATH

logger = logging.getLogger("assistant")


def setup_logging():
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        handlers=[
            logging.FileHandler(LOG_PATH, encoding="utf-8"),
            logging.StreamHandler(),
        ],
    )


def estimate_tokens(text: str) -> int:
    """Rough token estimate: ~1 token per 3.5 chars for Ukrainian/Cyrillic."""
    return max(1, len(text) // 3)


def parse_ukrainian_datetime(text: str, now: datetime | None = None) -> datetime | None:
    """Parse casual Ukrainian time expressions into datetime."""
    if now is None:
        now = datetime.now()
    text = text.lower().strip()

    # Direct ISO-like: "2025-06-01 18:00"
    m = re.search(r"(\d{4}-\d{2}-\d{2})\s+(\d{1,2}[:.]\d{2})", text)
    if m:
        try:
            return datetime.strptime(
                m.group(1) + " " + m.group(2).replace(".", ":"), "%Y-%m-%d %H:%M"
            )
        except ValueError:
            pass

    # Date dd.mm.yyyy or dd.mm
    m = re.search(r"(\d{1,2})\.(\d{1,2})(?:\.(\d{4}))?", text)
    if m:
        day = int(m.group(1))
        month = int(m.group(2))
        year = int(m.group(3)) if m.group(3) else now.year
        hour, minute = _extract_time(text, default_hour=9)
        try:
            return datetime(year, month, day, hour, minute)
        except ValueError:
            pass

    # "через X хвилин/годин/днів"
    m = re.search(r"через\s+(\d+)\s+(хвилин|хв|годин|год|днів|дні|день|дн)", text)
    if m:
        amount = int(m.group(1))
        unit = m.group(2)
        if unit.startswith("хв"):
            return now + timedelta(minutes=amount)
        elif unit.startswith("год"):
            return now + timedelta(hours=amount)
        elif unit.startswith("дн") or unit.startswith("день"):
            return now + timedelta(days=amount)

    # "через годину/півгодини"
    if "через годину" in text:
        return now + timedelta(hours=1)
    if "через півгодини" in text or "через пів години" in text:
        return now + timedelta(minutes=30)

    hour, minute = _extract_time(text, default_hour=None)

    day_offset = 0
    if "післязавтра" in text:
        day_offset = 2
    elif "завтра" in text:
        day_offset = 1
    elif "сьогодні" in text:
        day_offset = 0
    else:
        weekday = _parse_weekday(text)
        if weekday is not None:
            current_wd = now.weekday()
            diff = (weekday - current_wd) % 7
            if diff == 0:
                diff = 7
            day_offset = diff
        elif hour is not None:
            day_offset = 0
        else:
            return None

    if hour is None:
        hour = 9
    target = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
    target += timedelta(days=day_offset)
    return target


_WEEKDAYS = {
    "понеділок": 0, "понеділ": 0, "пн": 0,
    "вівторок": 1, "вівтор": 1, "вт": 1,
    "середа": 2, "серед": 2, "ср": 2,
    "четвер": 3, "чт": 3,
    "п'ятниц": 4, "пятниц": 4, "пт": 4,
    "субот": 5, "сб": 5,
    "неділ": 6, "нд": 6,
}

_TIME_OF_DAY = {
    "вранці": 8, "ранку": 8, "зранку": 8,
    "вдень": 13, "обід": 13, "полуд": 12,
    "ввечері": 19, "вечір": 19, "вечор": 19, "вечером": 19,
    "вночі": 23, "ніч": 23,
}


def _parse_weekday(text: str) -> int | None:
    for key, val in _WEEKDAYS.items():
        if key in text:
            return val
    return None


def _extract_time(text: str, default_hour: int | None = None) -> tuple[int | None, int]:
    # "о 18:30", "в 14.00", "на 9:00", "о 8 годині"
    m = re.search(r"(?:о|в|на)\s+(\d{1,2})[:.:](\d{2})", text)
    if m:
        return int(m.group(1)), int(m.group(2))

    m = re.search(r"(?:о|в|на)\s+(\d{1,2})\s*(?:годин|год)?", text)
    if m:
        return int(m.group(1)), 0

    # Just a bare hour: "18:00"
    m = re.search(r"(\d{1,2})[:.:](\d{2})", text)
    if m:
        return int(m.group(1)), int(m.group(2))

    # Time of day words
    for key, val in _TIME_OF_DAY.items():
        if key in text:
            return val, 0

    return default_hour, 0


def sanitize_filename(name: str) -> str:
    name = re.sub(r'[<>:"/\\|?*]', "_", name)
    name = name.strip(". ")
    if not name:
        name = "file"
    return name[:200]
