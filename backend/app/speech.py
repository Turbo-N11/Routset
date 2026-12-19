"""Server-side speech audio for devices where browser speech synthesis fails."""

from __future__ import annotations

import hashlib
import logging
import re
import shutil
import subprocess
import threading
import uuid
from pathlib import Path

logger = logging.getLogger(__name__)

SPEECH_CACHE_PATH = Path(__file__).resolve().parents[1] / ".cache" / "speech"
MAX_SPEECH_CHARS = 2500
MAX_CACHED_FILES = 300

VOICE_CONFIG = {
    "en": {"voice": "en", "speed": 150, "amplitude": 170},
    "hi": {"voice": "hi", "speed": 135, "amplitude": 170},
    "mr": {"voice": "mr", "speed": 135, "amplitude": 170},
}

_cache_lock = threading.Lock()


class SpeechUnavailable(RuntimeError):
    """Raised when no speech synthesis engine is available."""


def _prepare_text(text: str, language: str) -> str:
    cleaned = " ".join(str(text or "").split())
    currency_word = "रुपये" if language in ("hi", "mr") else "rupees"
    cleaned = re.sub(
        r"₹\s*([0-9][0-9,]*)",
        lambda match: f"{match.group(1)} {currency_word}",
        cleaned,
    )
    cleaned = cleaned.replace("₹", f" {currency_word} ")
    cleaned = re.sub(r"/q\b", " per quintal ", cleaned, flags=re.IGNORECASE)
    if language == "en":
        cleaned = cleaned.replace("%", " percent ")
    elif language == "hi":
        cleaned = cleaned.replace("%", " प्रतिशत ")
    else:
        cleaned = cleaned.replace("%", " टक्के ")
    cleaned = cleaned.replace("−", " minus ").replace("–", " to ")
    return " ".join(cleaned.split())


def _find_engine() -> str | None:
    return shutil.which("espeak-ng") or shutil.which("espeak")


def _prune_cache() -> None:
    try:
        files = sorted(SPEECH_CACHE_PATH.glob("*.wav"), key=lambda path: path.stat().st_mtime)
        for old in files[:-MAX_CACHED_FILES]:
            old.unlink(missing_ok=True)
    except OSError:
        pass


def synthesize_speech(text: str, language: str = "en") -> bytes:
    """Return WAV audio bytes, caching repeated phrases on disk."""
    language = language if language in VOICE_CONFIG else "en"
    config = VOICE_CONFIG[language]

    cleaned = _prepare_text(text, language)
    if not cleaned:
        raise ValueError("Speech text is empty")
    if len(cleaned) > MAX_SPEECH_CHARS:
        cleaned = cleaned[:MAX_SPEECH_CHARS].rsplit(" ", 1)[0].rstrip() + "."

    key_source = f"{config['voice']}:{config['speed']}:{config['amplitude']}:{cleaned}"
    key = hashlib.sha256(key_source.encode("utf-8")).hexdigest()
    cache_path = SPEECH_CACHE_PATH / f"{key}.wav"
    if cache_path.exists():
        try:
            cached = cache_path.read_bytes()
            if cached.startswith(b"RIFF"):
                return cached
        except OSError:
            pass

    engine = _find_engine()
    if not engine:
        raise SpeechUnavailable("No speech engine (espeak-ng) is installed on the server.")

    command = [
        engine,
        "-v",
        config["voice"],
        "-s",
        str(config["speed"]),
        "-a",
        str(config["amplitude"]),
        "--stdout",
        cleaned,
    ]
    try:
        result = subprocess.run(
            command,
            capture_output=True,
            timeout=20,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise SpeechUnavailable(f"Speech engine failed: {exc}") from exc

    audio = result.stdout
    if result.returncode != 0 or not audio.startswith(b"RIFF"):
        logger.warning("Speech engine error: %s", result.stderr.decode("utf-8", "ignore")[:300])
        raise SpeechUnavailable("Speech engine could not synthesize this text.")

    with _cache_lock:
        try:
            SPEECH_CACHE_PATH.mkdir(parents=True, exist_ok=True)
            temp_path = SPEECH_CACHE_PATH / f".{key}.{uuid.uuid4().hex}.tmp"
            temp_path.write_bytes(audio)
            temp_path.replace(cache_path)
            _prune_cache()
        except OSError as exc:
            logger.warning("Could not cache speech audio: %s", exc)

    return audio
