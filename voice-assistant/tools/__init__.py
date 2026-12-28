"""Tool registry for Gemini function calling."""

from tools.apps import list_allowed_apps_and_folders, open_app, open_folder

ALL_TOOLS = [
    open_app,
    open_folder,
    list_allowed_apps_and_folders,
]
