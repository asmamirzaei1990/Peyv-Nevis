# -*- coding: utf-8 -*-
import gc
from functools import lru_cache
from pathlib import Path
from faster_whisper import WhisperModel
from app.core.config import settings

try:
    from faster_whisper import BatchedInferencePipeline
    HAS_BATCHED = True
except ImportError:
    HAS_BATCHED = False

PROJECT_BASE_DIR = Path(__file__).resolve().parents[2]

LANGUAGE_PROMPTS = {
    "fa": "متن گفتار به زبان فارسی است. سلام و وقت بخیر. این یک ارائه آموزشی و کلاسیار صوتی است.",
    "en": "The speech is in English. Welcome to the lecture and audio presentation.",
    "ku": "سڵاو، بەخێربێن بۆ ئەم وانەیە. ئەمە دەقێکی فێرکاری و زانستییە بە زمانی کوردی سۆرانی و کرمانجی.",
    "ckb": "سڵاو، بەخێربێن بۆ ئەم وانەیە. ئەمە دەقێکی فێرکارییە بە زمانی کوردی سۆرانی.",
    "kmr": "Silav, hûn bi xêr hatin bo vê waneyê. Ev nivîseke perwerdehiyê ye bi zimanê Kurdî Kurmancî.",
}


def _resolve_model_path() -> str:
    configured_path = (settings.whisper_model_path or "").strip()
    if configured_path:
        candidate = Path(configured_path).expanduser()
        if not candidate.is_absolute():
            candidate = PROJECT_BASE_DIR / candidate
        if candidate.exists():
            return str(candidate.resolve())

    for model_folder in [f"faster-whisper-{settings.whisper_model}", "faster-whisper-medium", "faster-whisper-small"]:
        bundled = PROJECT_BASE_DIR / "whisper_models" / model_folder
        if bundled.exists():
            return str(bundled.resolve())

    return settings.whisper_model


@lru_cache(maxsize=1)
def get_model():
    base_model = WhisperModel(
        _resolve_model_path(),
        device=settings.whisper_device,
        compute_type=settings.whisper_compute_type,
        cpu_threads=settings.whisper_cpu_threads,
        num_workers=1,
    )
    if HAS_BATCHED:
        return BatchedInferencePipeline(model=base_model)
    return base_model


def transcribe_audio(audio_path: str | Path, language: str = "auto") -> dict:
    audio_file = Path(audio_path).expanduser().resolve()
    if not audio_file.is_file():
        raise FileNotFoundError(f"فایل صوتی پیدا نشد: {audio_file}")

    lang_code = (language or "auto").strip().lower()
    if lang_code not in {"auto", "fa", "en", "ku", "ckb", "kmr"}:
        lang_code = "auto"

    # Auto mode must remain genuinely automatic; forcing Persian here harms
    # Kurdish and English recognition.
    whisper_language = {
        "fa": "fa",
        "en": "en",
        "ku": "ku",
        "ckb": "ku",
        "kmr": "tr",
    }.get(lang_code)

    initial_prompt = LANGUAGE_PROMPTS.get(lang_code)
    model = get_model()

    transcribe_kwargs = {
        "language": whisper_language,
        "beam_size": 1,
        "vad_filter": True,
        "vad_parameters": {"min_silence_duration_ms": 500},
        "initial_prompt": initial_prompt,
        "condition_on_previous_text": False,
    }
    if HAS_BATCHED:
        transcribe_kwargs["batch_size"] = 8

    segments, info = model.transcribe(str(audio_file), **transcribe_kwargs)

    text_parts = [seg.text.strip() for seg in segments if seg.text.strip()]
    transcript = " ".join(text_parts).strip()
    gc.collect()

    if not transcript:
        raise RuntimeError("Whisper متنی از فایل صوتی تشخیص نداد.")

    detected = {
        "ckb": "ckb", "kmr": "kmr", "ku": "ku"
    }.get(lang_code, info.language or lang_code)

    return {
        "text": transcript,
        "language": detected,
        "duration": info.duration,
    }


def transcribe_persian(audio_path: str | Path, language: str = "auto") -> str:
    return transcribe_audio(audio_path, language=language)["text"]
