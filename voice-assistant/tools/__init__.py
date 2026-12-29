"""Tool registry for Gemini function calling."""

from tools.apps import list_allowed_apps_and_folders, open_app, open_folder
from tools.clock import get_time_and_date
from tools.notes import read_notes, save_note
from tools.web import web_search

ALL_TOOLS = [
    open_app,
    open_folder,
    list_allowed_apps_and_folders,
    save_note,
    read_notes,
    get_time_and_date,
    web_search,
]
