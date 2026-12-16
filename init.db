%%writefile utils.py
"""utils.py: date helpers and deadline colors for CampusGuide.

Deadlines are stored as text like "2026-12-20T10:00" (see db.py). This file turns
that text into real datetimes, works out how urgent each item is, and picks a color.
"""
from datetime import datetime, timedelta
from typing import Any, Optional

DEADLINE_FORMAT = "%Y-%m-%dT%H:%M"

# Urgency label -> color. These colors are used in the table and the Due Soon box.
URGENCY_COLORS = {
    "Done": "#9e9e9e",              # grey
    "Overdue": "#e53935",           # red
    "Due within 24h": "#fb8c00",    # orange
    "Due within 3 days": "#fdd835", # yellow
    "Later": "#43a047",             # green
}


def parse_deadline(text: str) -> datetime:
    """Turn 'YYYY-MM-DDTHH:MM' text into a datetime. Raises ValueError if the text is wrong."""
    return datetime.strptime(text, DEADLINE_FORMAT)


def format_deadline(text: str) -> str:
    """Return a readable date such as 'Sun, Dec 20 2026 at 10:00 AM'."""
    return parse_deadline(text).strftime("%a, %b %d %Y at %I:%M %p")


def get_urgency(deadline_text: str, status: str, now: Optional[datetime] = None) -> str:
    """Return the urgency label for one item.

    'now' is optional. The app leaves it out, and tests pass a fixed time.
    """
    if status == "Done":
        return "Done"
    now = now or datetime.now()
    time_until = parse_deadline(deadline_text) - now
    if time_until < timedelta(0):
        return "Overdue"
    if time_until <= timedelta(hours=24):
        return "Due within 24h"
    if time_until <= timedelta(days=3):
        return "Due within 3 days"
    return "Later"


def get_color(urgency: str) -> str:
    """Return the hex color for an urgency label. Unknown labels get grey."""
    return URGENCY_COLORS.get(urgency, URGENCY_COLORS["Done"])


def time_left_text(deadline_text: str, now: Optional[datetime] = None) -> str:
    """Return text like '2 days 3 hr left' or 'Overdue by 5 hr'."""
    now = now or datetime.now()
    seconds = (parse_deadline(deadline_text) - now).total_seconds()
    total_minutes = int(abs(seconds) // 60)
    days, rest = divmod(total_minutes, 24 * 60)
    hours, minutes = divmod(rest, 60)

    parts = []
    if days:
        parts.append(f"{days} day{'s' if days != 1 else ''}")
    if hours:
        parts.append(f"{hours} hr")
    if not parts:
        parts.append(f"{minutes} min")
    text = " ".join(parts)

    return f"Overdue by {text}" if seconds < 0 else f"{text} left"


def enrich_items(items: list[dict[str, Any]], now: Optional[datetime] = None) -> list[dict[str, Any]]:
    """Add urgency, color, readable deadline, and time left to each item.

    Takes the list from db.list_items() and returns new dictionaries.
    An empty list returns an empty list.
    """
    now = now or datetime.now()
    enriched = []
    for item in items:
        urgency = get_urgency(item["deadline"], item["status"], now)
        enriched.append({
            **item,
            "urgency": urgency,
            "color": get_color(urgency),
            "deadline_text": format_deadline(item["deadline"]),
            "time_left": time_left_text(item["deadline"], now) if urgency != "Done" else "Completed",
        })
    return enriched


def due_soon(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Return items that are overdue or due within 3 days. Used by the Due Soon box.

    Expects items that already went through enrich_items().
    """
    soon_labels = {"Overdue", "Due within 24h", "Due within 3 days"}
    return [item for item in items if item["urgency"] in soon_labels]
