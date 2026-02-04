import os
import sys
import traceback
import base64
import subprocess

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import app.audio as a  # noqa: E402


def main() -> None:
    ffmpeg = a._resolve_ffmpeg_path()
    print("resolved_ffmpeg:", ffmpeg)
    if not ffmpeg:
        raise SystemExit("ffmpeg not found")

    # Generate a tiny MP3 using ffmpeg's lavfi sine source (no extra deps)
    cmd = [
        ffmpeg,
        "-hide_banner",
        "-loglevel",
        "error",
        "-f",
        "lavfi",
        "-i",
        "sine=frequency=440:duration=1",
        "-ar",
        "16000",
        "-ac",
        "1",
        "-b:a",
        "64k",
        "-f",
        "mp3",
        "pipe:1",
    ]
    mp3 = subprocess.check_output(cmd)
    print("mp3bytes:", len(mp3))

    try:
        b64 = base64.b64encode(mp3).decode("ascii")
        audio, sr = a.decode_mp3_base64_to_float32_mono_16k(
            b64,
            max_audio_bytes=2_000_000,
            max_audio_seconds=10,
        )
        print("decoded_ok:", sr, audio.shape, float(audio.min()), float(audio.max()))
    except Exception as e:
        print("decode_err:", type(e).__name__, str(e))
        traceback.print_exc()


if __name__ == "__main__":
    main()

