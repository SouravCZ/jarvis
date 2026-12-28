"""Local text-to-speech using Piper (piper_tts) and sounddevice."""

import sounddevice as sd
from piper_tts import PiperVoice

import config


class SpeakerError(RuntimeError):
    """Raised when the Piper voice model or audio output device fails."""


class Speaker:
    """Synthesizes and plays spoken responses locally with Piper."""

    def __init__(self) -> None:
        model_path = config.PIPER_VOICE_MODEL
        if not model_path.exists():
            raise SpeakerError(
                f"Piper voice model not found at {model_path}. "
                f"Download it with: python -m piper_tts.download_voices --download-dir voices {model_path.stem}"
            )
        try:
            self.voice = PiperVoice.load(str(model_path))
        except Exception as exc:
            raise SpeakerError(f"Failed to load Piper voice model: {exc}") from exc

    def speak(self, text: str) -> None:
        """Speak the given text aloud through the default audio output device."""
        clean_text = text.strip()
        if not clean_text:
            return

        try:
            with sd.OutputStream(
                samplerate=self.voice.config.sample_rate,
                channels=1,
                dtype="int16",
            ) as stream:
                for chunk in self.voice.synthesize(clean_text):
                    stream.write(chunk.audio_int16_array)
        except sd.PortAudioError as exc:
            raise SpeakerError(
                f"Audio output error: {exc}. Check that your speakers or headphones are connected."
            ) from exc
