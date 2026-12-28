"""Mic recording (push-to-talk) and local faster-whisper transcription."""

import time
import keyboard
import numpy as np
import sounddevice as sd
from faster_whisper import WhisperModel

import config


class MicrophoneError(RuntimeError):
    """Raised when no working input microphone is available."""


def _load_whisper_model() -> WhisperModel:
    """Load faster-whisper on CUDA if available, otherwise fall back to CPU."""
    device = config.WHISPER_DEVICE
    if device in ("auto", "cuda"):
        try:
            model = WhisperModel(
                config.WHISPER_MODEL_SIZE,
                device="cuda",
                compute_type="int8_float16",
            )
            print(f"[listen] Loaded faster-whisper '{config.WHISPER_MODEL_SIZE}' on GPU (int8_float16).")
            return model
        except Exception as exc:
            if device == "cuda":
                raise RuntimeError(f"Failed to load faster-whisper on CUDA: {exc}") from exc
            print(f"[listen] CUDA unavailable ({exc}); falling back to CPU (int8).")

    model = WhisperModel(
        config.WHISPER_MODEL_SIZE,
        device="cpu",
        compute_type="int8",
    )
    print(f"[listen] Loaded faster-whisper '{config.WHISPER_MODEL_SIZE}' on CPU (int8).")
    return model


def check_microphone() -> None:
    """Verify that a default input device exists."""
    try:
        device_info = sd.query_devices(kind="input")
    except Exception as exc:
        raise MicrophoneError(
            "No microphone detected. Please connect or enable an input device and try again."
        ) from exc

    if not device_info or device_info.get("max_input_channels", 0) < 1:
        raise MicrophoneError(
            "Your default audio device has no input channels. Please select a working microphone in Windows Sound settings."
        )


class Listener:
    """Handles push-to-talk audio capture and local Whisper transcription."""

    def __init__(self) -> None:
        check_microphone()
        self.model = _load_whisper_model()

    def record_while_held(self) -> np.ndarray:
        """Wait for the hotkey, record audio while held, and return 16 kHz mono float32."""
        while not keyboard.is_pressed(config.HOTKEY):
            time.sleep(0.02)

        chunks: list[np.ndarray] = []

        def callback(indata: np.ndarray, frames: int, time_info, status) -> None:
            chunks.append(indata.copy())

        print("[listen] Recording... (release hotkey to stop)")
        try:
            with sd.InputStream(
                samplerate=config.SAMPLE_RATE,
                channels=1,
                dtype="float32",
                callback=callback,
            ):
                while keyboard.is_pressed(config.HOTKEY):
                    time.sleep(0.02)
        except sd.PortAudioError as exc:
            raise MicrophoneError(
                f"Microphone error during recording: {exc}. Check that your mic is connected and not muted/blocked."
            ) from exc

        if not chunks:
            return np.array([], dtype=np.float32)

        audio = np.concatenate(chunks, axis=0).flatten()
        duration = len(audio) / config.SAMPLE_RATE
        if duration < config.MIN_RECORD_SECONDS:
            return np.array([], dtype=np.float32)
        return audio

    def transcribe(self, audio: np.ndarray) -> str:
        """Transcribe a 16 kHz float32 audio array into text."""
        if audio.size == 0:
            return ""

        segments, _ = self.model.transcribe(
            audio,
            beam_size=5,
            vad_filter=True,
        )
        return " ".join(segment.text.strip() for segment in segments).strip()

    def listen_once(self) -> str:
        """Record one push-to-talk utterance and return its transcript."""
        audio = self.record_while_held()
        if audio.size == 0:
            return ""
        return self.transcribe(audio)
