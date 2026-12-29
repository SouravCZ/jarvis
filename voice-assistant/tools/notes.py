"""Save and read personal notes in data/notes.txt."""

from datetime import datetime

import config


def save_note(text: str) -> str:
    """Save a note to the local notes file.

    Args:
        text: The note content to save.
    """
    clean_text = text.strip()
    if not clean_text:
        return "Cannot save an empty note."

    config.NOTES_FILE.parent.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M")
    with config.NOTES_FILE.open("a", encoding="utf-8") as f:
        f.write(f"[{timestamp}] {clean_text}\n")

    return f"Saved note: {clean_text}"


def read_notes() -> str:
    """Read all saved notes from the local notes file."""
    if not config.NOTES_FILE.exists():
        return "You have no saved notes yet."

    content = config.NOTES_FILE.read_text(encoding="utf-8").strip()
    if not content:
        return "You have no saved notes yet."

    return f"Your saved notes:\n{content}"
