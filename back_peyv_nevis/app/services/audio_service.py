# -*- coding: utf-8 -*-
import json
import subprocess
from pathlib import Path
from app.core.config import settings

def get_audio_duration(source: Path) -> float:
    """Return media duration in seconds using ffprobe."""
    source = Path(source)
    if not source.is_file():
        raise FileNotFoundError(f"فایل صوتی ورودی پیدا نشد: {source}")
    command = [
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "json", str(source),
    ]
    try:
        result = subprocess.run(command, capture_output=True, text=True, timeout=30, check=False)
    except FileNotFoundError as exc:
        raise RuntimeError("ffprobe پیدا نشد؛ نصب FFmpeg و PATH را بررسی کنید.") from exc
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError("بررسی مدت فایل صوتی بیش از حد طول کشید.") from exc
    if result.returncode != 0:
        raise RuntimeError(f"فایل صوتی قابل خواندن نیست: {(result.stderr or '')[-800:]}")
    try:
        duration = float(json.loads(result.stdout)["format"]["duration"])
    except (ValueError, TypeError, KeyError, json.JSONDecodeError) as exc:
        raise RuntimeError("مدت فایل صوتی قابل تشخیص نیست.") from exc
    if duration <= 0:
        raise RuntimeError("مدت فایل صوتی نامعتبر است.")
    return duration

def denoise_audio(source: Path, destination: Path) -> Path:
    """Convert audio to mono 16 kHz PCM WAV without changing playback speed."""
    source, destination = Path(source), Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    if not source.is_file():
        raise FileNotFoundError(f"فایل صوتی ورودی پیدا نشد: {source}")
    command = [
        "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
        "-i", str(source), "-map", "0:a:0", "-vn",
        "-ac", "1", "-ar", "16000",
        "-af", "highpass=f=80,lowpass=f=7500",
        "-c:a", "pcm_s16le", str(destination),
    ]
    try:
        result = subprocess.run(command, capture_output=True, text=True,
                                timeout=settings.ffmpeg_timeout_seconds, check=False)
    except FileNotFoundError as exc:
        raise RuntimeError("FFmpeg پیدا نشد؛ نصب و PATH را بررسی کنید.") from exc
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError("تبدیل صوت بیش از ۱۵ دقیقه طول کشید.") from exc
    if result.returncode != 0:
        raise RuntimeError(f"FFmpeg نتوانست صوت را تبدیل کند: {(result.stderr or 'unknown error')[-1500:]}")
    if not destination.is_file() or destination.stat().st_size == 0:
        raise RuntimeError("فایل WAV خروجی ایجاد نشد یا خالی است.")
    return destination
