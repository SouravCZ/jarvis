"""Desktop interface (CustomTkinter + pystray) for the voice assistant."""

import logging
import os
import sys
import threading
import time

# Under pythonw.exe on Windows, stdout/stderr are None; redirect to devnull so libraries don't fail.
if sys.stdout is None:
    sys.stdout = open(os.devnull, "w", encoding="utf-8")
if sys.stderr is None:
    sys.stderr = open(os.devnull, "w", encoding="utf-8")

import customtkinter as ctk
import keyboard
import pystray
from PIL import Image, ImageDraw

import config
from assistant.brain import Brain, BrainError
from assistant.listen import Listener, MicrophoneError
from assistant.speak import Speaker, SpeakerError
from tools import ALL_TOOLS


def _setup_logger() -> logging.Logger:
    """Configure file logger for errors at data/log.txt."""
    config.DATA_DIR.mkdir(parents=True, exist_ok=True)
    logger = logging.getLogger("voice_assistant")
    logger.setLevel(logging.ERROR)
    if not logger.handlers:
        handler = logging.FileHandler(config.LOG_FILE, encoding="utf-8")
        formatter = logging.Formatter("%(asctime)s [%(levelname)s] %(message)s")
        handler.setFormatter(formatter)
        logger.addHandler(handler)
    return logger


def _create_tray_image() -> Image.Image:
    """Create a simple microphone-style icon for the system tray."""
    img = Image.new("RGBA", (64, 64), (24, 24, 28, 255))
    draw = ImageDraw.Draw(img)
    draw.ellipse((8, 8, 56, 56), fill=(37, 99, 235, 255))
    draw.rounded_rectangle((26, 16, 38, 36), radius=6, fill=(255, 255, 255, 255))
    draw.arc((20, 24, 44, 44), start=0, end=180, fill=(255, 255, 255, 255), width=3)
    draw.line((32, 44, 32, 50), fill=(255, 255, 255, 255), width=3)
    draw.line((24, 50, 40, 50), fill=(255, 255, 255, 255), width=3)
    return img


class VoiceAssistantApp(ctk.CTk):
    """Small desktop window with status, chat history, Talk button, and tray icon."""

    STATUS_COLORS = {
        "Initializing...": "#9CA3AF",
        "Idle": "#22C55E",
        "Listening": "#EF4444",
        "Thinking": "#F59E0B",
        "Speaking": "#3B82F6",
        "Error": "#EF4444",
    }

    def __init__(self) -> None:
        super().__init__()
        self.logger = _setup_logger()

        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

        self.title("Voice Assistant")
        self.geometry("420x520")
        self.minsize(360, 420)
        self.protocol("WM_DELETE_WINDOW", self.hide_to_tray)

        self.listener: Listener | None = None
        self.brain: Brain | None = None
        self.speaker: Speaker | None = None

        self._busy_lock = threading.Lock()
        self._recording_via_button = False
        self._had_error = False
        self._stop_event = threading.Event()
        self._running = True
        self.tray_icon: pystray.Icon | None = None

        self._build_ui()
        self._start_tray()
        threading.Thread(target=self._initialize_backend, daemon=True).start()

    def _build_ui(self) -> None:
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        header = ctk.CTkFrame(self)
        header.grid(row=0, column=0, padx=12, pady=(12, 6), sticky="ew")
        header.grid_columnconfigure(1, weight=1)

        self.status_dot = ctk.CTkLabel(header, text="●", font=("Segoe UI", 16), text_color="#9CA3AF")
        self.status_dot.grid(row=0, column=0, padx=(10, 6), pady=8)

        self.status_label = ctk.CTkLabel(header, text="Initializing...", font=("Segoe UI", 14, "bold"))
        self.status_label.grid(row=0, column=1, padx=4, pady=8, sticky="w")

        self.hotkey_hint = ctk.CTkLabel(
            header,
            text=f"Hotkey: {config.HOTKEY}",
            font=("Segoe UI", 11),
            text_color="#9CA3AF",
        )
        self.hotkey_hint.grid(row=0, column=2, padx=10, pady=8, sticky="e")

        self.chat_box = ctk.CTkTextbox(self, wrap="word", font=("Segoe UI", 13), state="disabled")
        self.chat_box.grid(row=1, column=0, padx=12, pady=6, sticky="nsew")

        self.talk_button = ctk.CTkButton(
            self,
            text="Loading...",
            height=42,
            font=("Segoe UI", 14, "bold"),
            state="disabled",
            command=self._on_talk_clicked,
        )
        self.talk_button.grid(row=2, column=0, padx=12, pady=(6, 12), sticky="ew")

    def _set_status(self, status: str) -> None:
        def update() -> None:
            color = self.STATUS_COLORS.get(status, "#9CA3AF")
            self.status_label.configure(text=status)
            self.status_dot.configure(text_color=color)

        self.after(0, update)

    def _append_chat(self, sender: str, message: str) -> None:
        def update() -> None:
            self.chat_box.configure(state="normal")
            if self.chat_box.get("1.0", "end-1c"):
                self.chat_box.insert("end", "\n\n")
            self.chat_box.insert("end", f"{sender}: {message}")
            self.chat_box.see("end")
            self.chat_box.configure(state="disabled")

        self.after(0, update)

    def _report_error(self, message: str, exc: Exception | None = None) -> None:
        self._had_error = True
        if exc is not None:
            self.logger.error("%s: %s", message, exc, exc_info=exc)
        else:
            self.logger.error("%s", message)
        self._set_status("Error")
        self._append_chat("Error", message)

    def _set_button_state(self, text: str, state: str = "normal") -> None:
        self.after(0, lambda: self.talk_button.configure(text=text, state=state))

    def _initialize_backend(self) -> None:
        try:
            self.listener = Listener()
            self.brain = Brain(tools=ALL_TOOLS)
            self.speaker = Speaker()
        except (MicrophoneError, BrainError, SpeakerError) as exc:
            self._report_error(str(exc), exc)
            self._set_button_state("Unavailable", "disabled")
            return
        except Exception as exc:
            self._report_error(f"Startup failed: {exc}", exc)
            self._set_button_state("Unavailable", "disabled")
            return

        self._set_status("Idle")
        self._set_button_state("Talk", "normal")
        self._append_chat("System", f"Ready. Click Talk or hold {config.HOTKEY} to speak.")
        threading.Thread(target=self._hotkey_loop, daemon=True).start()

    def _on_talk_clicked(self) -> None:
        if not self._recording_via_button:
            if not self._busy_lock.acquire(blocking=False):
                return
            self._recording_via_button = True
            self._stop_event.clear()
            self._set_button_state("Stop", "normal")
            threading.Thread(target=self._run_button_turn, daemon=True).start()
        else:
            self._stop_event.set()
            self._set_button_state("Processing...", "disabled")

    def _run_button_turn(self) -> None:
        self._had_error = False
        try:
            self._set_status("Listening")
            audio = self.listener.record_until_stop(self._stop_event)
            self._process_audio(audio)
        except Exception as exc:
            self._report_error(str(exc), exc)
        finally:
            self._recording_via_button = False
            self._busy_lock.release()
            self._set_button_state("Talk", "normal")
            if not self._had_error:
                self._set_status("Idle")

    def _hotkey_loop(self) -> None:
        while self._running:
            try:
                if keyboard.is_pressed(config.HOTKEY):
                    if self._busy_lock.acquire(blocking=False):
                        self._had_error = False
                        try:
                            self._set_button_state("Listening...", "disabled")
                            self._set_status("Listening")
                            audio = self.listener.record_while_held()
                            self._process_audio(audio)
                        except Exception as exc:
                            self._report_error(str(exc), exc)
                        finally:
                            self._busy_lock.release()
                            self._set_button_state("Talk", "normal")
                            if not self._had_error:
                                self._set_status("Idle")
                    while self._running and keyboard.is_pressed(config.HOTKEY):
                        time.sleep(0.05)
            except Exception as exc:
                self._report_error(f"Hotkey listener error: {exc}", exc)
                time.sleep(1.0)
            time.sleep(0.03)

    def _process_audio(self, audio) -> None:
        if audio.size == 0:
            return

        self._set_status("Thinking")
        transcript = self.listener.transcribe(audio)
        if not transcript:
            return

        self._append_chat("You", transcript)
        try:
            reply = self.brain.think(transcript)
        except BrainError as exc:
            self._report_error(str(exc), exc)
            return

        self._append_chat("Assistant", reply)
        self._set_status("Speaking")
        try:
            self.speaker.speak(reply)
        except SpeakerError as exc:
            self._report_error(str(exc), exc)

    def _start_tray(self) -> None:
        menu = pystray.Menu(
            pystray.MenuItem("Show", self._on_tray_show, default=True),
            pystray.MenuItem("Quit", self._on_tray_quit),
        )
        self.tray_icon = pystray.Icon("voice_assistant", _create_tray_image(), "Voice Assistant", menu)
        threading.Thread(target=self.tray_icon.run, daemon=True).start()

    def hide_to_tray(self) -> None:
        self.withdraw()

    def show_window(self) -> None:
        self.deiconify()
        self.lift()
        self.focus_force()

    def _on_tray_show(self, icon=None, item=None) -> None:
        self.after(0, self.show_window)

    def _on_tray_quit(self, icon=None, item=None) -> None:
        self._running = False
        self._stop_event.set()
        if self.tray_icon is not None:
            self.tray_icon.stop()
        self.after(0, self.destroy)


def main() -> None:
    app = VoiceAssistantApp()
    app.mainloop()


if __name__ == "__main__":
    main()
