from __future__ import annotations

import base64
import binascii
import glob
import io
import os
import subprocess
from shutil import which

import numpy as np
from mutagen.mp3 import MP3


class AudioDecodeError(ValueError):
    pass


def _resolve_ffmpeg_path() -> str | None:
    """
    Best-effort resolution for Windows where winget installs ffmpeg but the
    current process doesn't see updated PATH yet.
    """
    direct = which("ffmpeg") or which("avconv")
    if direct:
        return direct

    localappdata = os.environ.get("LOCALAPPDATA")
    if not localappdata:
        return None

    # Winget typical location (Gyan.FFmpeg):
    # %LOCALAPPDATA%\Microsoft\WinGet\Packages\Gyan.FFmpeg_*\ffmpeg-*-full_build\bin\ffmpeg.exe
    pattern = os.path.join(
        localappdata,
        "Microsoft",
        "WinGet",
        "Packages",
        "Gyan.FFmpeg_*",
        "ffmpeg-*-full_build",
        "bin",
        "ffmpeg.exe",
    )
    matches = sorted(glob.glob(pattern))
    return matches[-1] if matches else None


def _looks_like_mp3(data: bytes) -> bool:
    # MP3 may start with ID3 tag or frame sync (0xFFEx)
    if len(data) < 3:
        return False
    if data[:3] == b"ID3":
        return True
    return len(data) >= 2 and data[0] == 0xFF and (data[1] & 0xE0) == 0xE0


def decode_mp3_base64_to_float32_mono_16k(
    b64: str,
    *,
    max_audio_bytes: int,
    max_audio_seconds: int,
) -> tuple[np.ndarray, int]:
    """
    Returns (audio_float32_mono, sample_rate=16000).
    """
    ffmpeg_path = _resolve_ffmpeg_path()
    if not ffmpeg_path:
        raise AudioDecodeError(
            "ffmpeg is not installed or not available (required for MP3 decoding)."
        )

    try:
        padded = b64.strip()
        # Add missing padding if needed
        missing = (-len(padded)) % 4
        if missing:
            padded = padded + ("=" * missing)
        raw = base64.b64decode(padded, validate=True)
    except (binascii.Error, ValueError) as e:
        raise AudioDecodeError("Invalid base64 payload.") from e

    if len(raw) > max_audio_bytes:
        raise AudioDecodeError("Audio too large after base64 decode.")

    if not _looks_like_mp3(raw):
        raise AudioDecodeError("Decoded bytes do not look like an MP3 file.")

    try:
        mp3info = MP3(io.BytesIO(raw))
        if getattr(mp3info, "info", None) is None or mp3info.info.length is None:
            raise AudioDecodeError("Could not read MP3 duration.")
        if float(mp3info.info.length) > float(max_audio_seconds):
            raise AudioDecodeError("Audio duration exceeds server limit.")
    except AudioDecodeError:
        raise
    except Exception as e:
        raise AudioDecodeError("Failed to parse MP3 metadata.") from e

    # Decode MP3 -> 16kHz mono PCM (s16le) using ffmpeg directly (no ffprobe).
    cmd = [
        ffmpeg_path,
        "-hide_banner",
        "-loglevel",
        "error",
        "-i",
        "pipe:0",
        "-f",
        "s16le",
        "-ac",
        "1",
        "-ar",
        "16000",
        "pipe:1",
    ]
    try:
        proc = subprocess.run(
            cmd,
            input=raw,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
    except Exception as e:
        raise AudioDecodeError("Failed to run ffmpeg for MP3 decode.") from e

    if proc.returncode != 0 or not proc.stdout:
        err = proc.stderr.decode("utf-8", errors="ignore").strip()
        raise AudioDecodeError(f"Failed to decode MP3 with ffmpeg. {err}".strip())

    samples = np.frombuffer(proc.stdout, dtype=np.int16)
    max_samples = int(max_audio_seconds * 16000) + 1
    if samples.size > max_samples:
        raise AudioDecodeError("Audio duration exceeds server limit.")

    audio = (samples.astype(np.float32) / 32768.0).clip(-1.0, 1.0)
    return audio, 16000

