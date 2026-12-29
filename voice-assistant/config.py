"""Configuration: hotkey, model names, and app/folder paths."""

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
VOICES_DIR = BASE_DIR / "voices"
NOTES_FILE = DATA_DIR / "notes.txt"
LOG_FILE = DATA_DIR / "log.txt"

# Push-to-talk hotkey (hold to record, release to transcribe)
HOTKEY = "ctrl+space"

# Audio recording settings (16 kHz mono is Whisper's native format)
SAMPLE_RATE = 16000
MIN_RECORD_SECONDS = 0.25

# faster-whisper settings (sized for 16 GB RAM + 4 GB GPU)
WHISPER_MODEL_SIZE = "small"
WHISPER_DEVICE = "auto"  # "auto" tries CUDA first, then falls back to CPU

# Gemini API settings (free-tier Flash-Lite model)
GEMINI_MODEL = "gemini-3.5-flash-lite"
SYSTEM_PROMPT = (
    "You are a helpful personal voice assistant running on the user's Windows laptop "
    "with a desktop window, a Talk button (click to start, click again to stop), and a "
    "Ctrl+Space push-to-talk hotkey. "
    "Keep your replies concise, clear, and natural for spoken output. "
    "Avoid markdown formatting like bullet lists or asterisks unless necessary. "
    "Only open apps and folders that are explicitly configured."
)

# Piper TTS settings
PIPER_VOICE_MODEL = VOICES_DIR / "en_US-lessac-medium.onnx"

# Allowed applications (lowercase name -> executable name or full path)
APPS: dict[str, str] = {
    "notepad": "notepad.exe",
    "calculator": "calc.exe",
    "paint": "mspaint.exe",
    "explorer": "explorer.exe",
    "chrome": r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    "edge": r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    "vscode": str(Path.home() / "AppData/Local/Programs/Microsoft VS Code/Code.exe"),
}

# Allowed folders (lowercase name -> Path)
FOLDERS: dict[str, Path] = {
    "desktop": Path.home() / "Desktop",
    "documents": Path.home() / "Documents",
    "downloads": Path.home() / "Downloads",
    "pictures": Path.home() / "Pictures",
    "music": Path.home() / "Music",
    "videos": Path.home() / "Videos",
    "jarvis": BASE_DIR.parent,
}
