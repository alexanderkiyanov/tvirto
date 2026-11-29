"""Date window choices offered as buttons."""

from datetime import date, timedelta

PICK_DAYS = 14


def window(choice: str, today: date) -> tuple[date, date]:
    """Map a button value to an inclusive (from, to) date window."""
    if choice == "today":
        return today, today
    if choice == "tomorrow":
        d = today + timedelta(days=1)
        return d, d
    if choice == "week":
        return today, today + timedelta(days=6)
    d = date.fromisoformat(choice)
    if not today <= d <= today + timedelta(days=PICK_DAYS):
        raise ValueError("date out of range")
    return d, d


def pick_days(today: date) -> list[date]:
    return [today + timedelta(days=i) for i in range(PICK_DAYS)]
