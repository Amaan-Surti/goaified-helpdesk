"""Speech to text (Whisper) and text to speech (Piper). Both run inside the container, with no key and no cost."""

import io
import os
import re
import threading
import wave
from pathlib import Path

from faster_whisper import WhisperModel
from piper import PiperVoice

MODEL_DIR = Path(os.getenv("MODEL_DIR", "models"))
VOICE = "en_US-ljspeech-medium"
WORDS = "Tidewell helpdesk. Employee E102, E103. VPN, laptop, annual leave, sick leave, carry over, raise a ticket."

_lock = threading.Lock()      # one speech job at a time
_whisper = _voice = None


def load() -> None:
    global _whisper, _voice
    _whisper = _whisper or WhisperModel(str(MODEL_DIR / "whisper"), device="cpu", compute_type="int8")
    _voice = _voice or PiperVoice.load(MODEL_DIR / f"{VOICE}.onnx")


def tidy(text: str) -> str:
    """Whisper writes "E-102" or "e 102" for a spoken employee ID."""
    return re.sub(r"\bE[\s-]?(\d)[\s-]?(\d)[\s-]?(\d)\b", r"E\1\2\3", text.strip(), flags=re.I)


def listen(audio: bytes) -> str:
    """The words in a recording, or '' if nobody spoke."""
    with _lock:
        load()
        parts, _ = _whisper.transcribe(io.BytesIO(audio), language="en", beam_size=5, vad_filter=True,
                                       initial_prompt=WORDS, condition_on_previous_text=False)
        return tidy(" ".join(p.text.strip() for p in parts))


def for_voice(text: str) -> str:
    """Take out what sounds odd: source numbers, brackets, IDs read as one big number."""
    text = re.sub(r"\s*\[\d+\]", "", text)
    text = re.sub(r"\[(.+?) hidden\]", r"\1 hidden", text)
    return re.sub(r"\b(E|T-)(\d+)\b", lambda m: m[1].strip("-") + " " + " ".join(m[2]), text)


def speak(text: str) -> bytes:
    """A WAV file of the text."""
    out = io.BytesIO()
    with _lock:
        load()
        with wave.open(out, "wb") as file:
            _voice.synthesize_wav(for_voice(text), file)
    return out.getvalue()
