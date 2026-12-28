"""Safe app and folder launcher restricted strictly to entries in config.py."""

import os
import subprocess
from pathlib import Path

import config


def open_app(name: str) -> str:
    """Open an application listed in config.APPS.

    Args:
        name: The name of the application to open (e.g., 'notepad', 'calculator', 'chrome').
    """
    key = name.strip().lower()
    if key not in config.APPS:
        allowed = ", ".join(sorted(config.APPS))
        return f"'{name}' is not in the allowed apps list. Allowed apps: {allowed}."

    target = config.APPS[key]
    target_path = Path(target)
    if (target_path.is_absolute() or "/" in target or "\\" in target) and not target_path.exists():
        return f"App '{key}' is configured at '{target}', but that file was not found."

    try:
        subprocess.Popen([target], shell=False)
        return f"Opened {key}."
    except OSError as exc:
        return f"Could not open '{key}': {exc}"


def open_folder(name: str) -> str:
    """Open a folder listed in config.FOLDERS in Windows File Explorer.

    Args:
        name: The name of the folder to open (e.g., 'downloads', 'documents', 'desktop').
    """
    key = name.strip().lower()
    if key not in config.FOLDERS:
        allowed = ", ".join(sorted(config.FOLDERS))
        return f"'{name}' is not in the allowed folders list. Allowed folders: {allowed}."

    folder_path = config.FOLDERS[key]
    if not folder_path.exists():
        return f"Folder '{key}' does not exist at '{folder_path}'."

    try:
        os.startfile(str(folder_path))
        return f"Opened the {key} folder."
    except OSError as exc:
        return f"Could not open folder '{key}': {exc}"


def list_allowed_apps_and_folders() -> str:
    """List all applications and folders configured in config.py."""
    apps = ", ".join(sorted(config.APPS))
    folders = ", ".join(sorted(config.FOLDERS))
    return f"Allowed apps: {apps}. Allowed folders: {folders}."
