"""Time and date utilities."""

from datetime import datetime


def get_time_and_date() -> str:
    """Return the current local time and date."""
    now = datetime.now()
    time_str = now.strftime("%I:%M %p").lstrip("0")
    date_str = now.strftime("%A, %B %d, %Y")
    return f"It is {time_str} on {date_str}."
