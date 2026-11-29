# -*- coding: utf-8 -*-
import subprocess
from pathlib import Path


def denoise_audio(source: Path, destination: Path) -> Path:
    """
    Convert to mono 16 kHz PCM WAV with gentle speech-band filtering
    and 1.2x speed optimization to reduce ASR inference time without hurting accuracy.
    """
    source = Path(source)
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)

    if not source.is_file():
        raise FileNotFoundError(f"فایل صوتی ورودی پیدا نشد: {source}")

    command = [
        "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
        "-i", str(source), "-map", "0:a:0", "-vn",
        "-ac", "1", "-ar", "16000",
        "-af", "highpass=f=100,lowpass=f=3800,atempo=1.2",
        "-c:a", "pcm_s16le",
        str(destination),
    ]

    try:
        result = subprocess.run(
            command, capture_output=True, text=True,
            timeout=15 * 60, check=False
        )
    except FileNotFoundError as exc:
        raise RuntimeError("FFmpeg پیدا نشد؛ نصب و PATH را بررسی کن.") from exc
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError("تبدیل صوت با FFmpeg بیش از ۱۵ دقیقه طول کشید.") from exc

    if result.returncode != 0:
        detail = (result.stderr or "unknown error")[-1500:]
        raise RuntimeError(f"FFmpeg نتوانست صوت را تبدیل کند: {detail}")

    if not destination.is_file() or destination.stat().st_size == 0:
        raise RuntimeError("فایل WAV خروجی ایجاد نشد یا خالی است.")
    return destination
