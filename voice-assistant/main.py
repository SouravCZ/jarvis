"""Main entry point: hotkey -> listen -> think -> speak."""

import sys

import config
from assistant.brain import Brain, BrainError
from assistant.listen import Listener, MicrophoneError
from assistant.speak import Speaker, SpeakerError
from tools import ALL_TOOLS


def main() -> None:
    try:
        listener = Listener()
        brain = Brain(tools=ALL_TOOLS)
        speaker = Speaker()
    except (MicrophoneError, BrainError, SpeakerError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)

    print(f"Ready! Hold [{config.HOTKEY}] to talk. Press Ctrl+C to exit.")
    try:
        while True:
            transcript = listener.listen_once()
            if not transcript:
                print("[listen] (no speech detected)")
                continue

            print(f"You: {transcript}")
            try:
                reply = brain.think(transcript)
                print(f"Assistant: {reply}")
                speaker.speak(reply)
            except BrainError as exc:
                print(f"Assistant error: {exc}")
            except SpeakerError as exc:
                print(f"Speaker error: {exc}")
    except KeyboardInterrupt:
        print("\nExiting.")
    except MicrophoneError as exc:
        print(f"\nError: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
