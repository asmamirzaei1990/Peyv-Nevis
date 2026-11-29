import json
import httpx
from app.core.config import settings

LANG_NAMES = {
    "fa": "فارسی (Persian)",
    "en": "انگلیسی (English)",
    "ku": "کوردی (Kurdish - سۆرانی/کرمانجی)",
    "ckb": "کوردی سۆرانی (Kurdish Sorani)",
    "kmr": "کوردی کرمانجی (Kurdish Kurmanji)",
    "auto": "تشخیص خودکار از بین فارسی، انگلیسی یا کوردی",
}


async def _ollama(prompt: str, system: str) -> str:
    url = settings.ollama_url.rstrip("/") + "/api/chat"
    payload = {
        "model": settings.ollama_model,
        "stream": False,
        "format": "json",
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": prompt},
        ],
        "options": {
           # "temperature": 0.1,
          #  "num_ctx": 4096,
             "temperature": 0.1,
            "num_ctx": 2048,      # کاهش حافظه مصرفی برای سرعت ۲ برابری روی CPU
            "num_predict": 600,
        },
    }
    timeout = httpx.Timeout(connect=10.0, read=600.0, write=60.0, pool=10.0)

    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.post(url, json=payload)
            response.raise_for_status()
            body = response.json()
            content = body.get("message", {}).get("content")
            if not isinstance(content, str) or not content.strip():
                raise RuntimeError("پاسخ Ollama خالی یا نامعتبر بود.")
            return content
    except httpx.TimeoutException as exc:
        raise RuntimeError("زمان انتظار برای پاسخ Ollama تمام شد.") from exc
    except httpx.HTTPStatusError as exc:
        detail = exc.response.text[:500]
        raise RuntimeError(f"Ollama خطای HTTP برگرداند: {exc.response.status_code} - {detail}") from exc
    except httpx.HTTPError as exc:
        raise RuntimeError(f"ارتباط با Ollama برقرار نشد: {exc}") from exc
    except (ValueError, TypeError) as exc:
        raise RuntimeError("پاسخ Ollama معتبر نبود.") from exc


async def generate_learning_materials(transcript: str, language: str = "auto") -> dict:
    if not transcript or not transcript.strip():
        raise ValueError("Transcript is empty")

    lang_code = (language or "auto").strip().lower()
    target_lang = LANG_NAMES.get(lang_code, LANG_NAMES["auto"])
    is_long_text = len(transcript) > 2500

    if lang_code in ["ku", "ckb", "kmr"]:
        system = (
            "You are a Kurdish language editor (Sorani and Kurmanji). "
            "Fix phonetic transcription errors into proper Kurdish orthography (ڕ, ڵ, ۆ, ێ, ە for Sorani; standard Latin for Kurmanji). "
            "Do NOT translate Kurdish into Persian or Arabic. Do NOT invent words or remove names. "
            "Return valid JSON with keys: 'corrected_text', 'summary', 'tags' (5 strings), 'questions' (3 strings) strictly in Kurdish."
        )
        fallback_tag = "خاڵی گرنگ"
        fallback_q = "بابەتی سەرەکی ئەم بەشە چییە؟"
    elif lang_code == "en":
        system = (
            "You are an English academic editor. Fix phonetic speech-to-text typos without deleting names or summarizing. "
            "Return valid JSON with keys: 'corrected_text', 'summary', 'tags' (5 strings), 'questions' (3 strings) strictly in English."
        )
        fallback_tag = "Key Topic"
        fallback_q = "What is the main concept discussed in this section?"
    else:
        system = (
            f"You are an educational assistant specializing in {target_lang}. "
            "Preserve the exact language of the transcript. Do not translate it. "
            "Correct phonetic typos and punctuation without deleting names. "
            "Return valid JSON with keys: 'corrected_text', 'summary', 'tags' (5 strings), 'questions' (3 strings)."
        )
        fallback_tag = "نکته آموزشی"
        fallback_q = "مفهوم اصلی این بخش چیست؟"

    # بهینه‌سازی سرعت برای فایل‌های طولانی: جلوگیری از قفل شدن CPU برای بازنویسی هزاران کلمه
    if is_long_text:
        sample_text = transcript[:1500] + "\n...\n" + transcript[-1000:]
        prompt = (
            f"Target Language: {target_lang}\n"
            "The transcript is long. Return an empty string \"\" for 'corrected_text', and generate a concise 'summary', "
            "5 keyword 'tags', and 3 review 'questions' in the EXACT SAME language as the text:\n\n"
            f"{sample_text}"
        )
    else:
        prompt = (
            f"Target Language: {target_lang}\n"
            "Edit and punctuate the raw transcript below without deleting any names or sentences, and generate an educational summary, "
            "5 keyword tags, and 3 review questions in the EXACT SAME language as the transcript:\n\n"
            f"{transcript}"
        )

    last_error = None
    for attempt in range(2):
        raw = await _ollama(prompt, system)
        try:
            data = json.loads(raw)
            if not isinstance(data, dict):
                raise ValueError("JSON root must be an object")

            corrected = str(data.get("corrected_text") or transcript).strip()
            summary = str(data.get("summary") or "").strip()

            tags_raw = data.get("tags") if isinstance(data.get("tags"), list) else []
            questions_raw = data.get("questions") if isinstance(data.get("questions"), list) else []

            tags = [str(x).strip() for x in tags_raw if str(x).strip()][:5]
            questions = [str(x).strip() for x in questions_raw if str(x).strip()][:3]

            if not summary:
                summary = corrected[:300] + "..."
            while len(tags) < 5:
                tags.append(f"{fallback_tag} {len(tags) + 1}")
            while len(questions) < 3:
                questions.append(fallback_q)

            return {
                "corrected_text": corrected,
                "summary": summary,
                "tags": tags,
                "questions": questions,
            }
        except (TypeError, ValueError, json.JSONDecodeError) as exc:
            last_error = exc

    raise RuntimeError(f"خروجی Ollama پس از دو تلاش معتبر نبود: {last_error}")
