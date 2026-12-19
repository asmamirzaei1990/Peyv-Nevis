
import json
import httpx

from app.core.config import settings


class OllamaServiceError(RuntimeError):
    """Raised when Ollama cannot produce a valid response."""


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
            "temperature": 0.1,
            "num_ctx": 4096,
            "num_predict": 1600,
        },
    }

    timeout = httpx.Timeout(
        connect=10.0,
        read=600.0,
        write=60.0,
        pool=10.0,
    )

    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.post(url, json=payload)
            response.raise_for_status()

            body = response.json()
            message = body.get("message", {})
            content = message.get("content")

            if not isinstance(content, str) or not content.strip():
                raise OllamaServiceError(
                    "پاسخ Ollama خالی یا نامعتبر بود."
                )

            return content

    except httpx.TimeoutException as exc:
        raise OllamaServiceError(
            "زمان انتظار برای پاسخ Ollama تمام شد؛ "
            "وضعیت مدل و منابع سیستم را بررسی کنید."
        ) from exc

    except httpx.HTTPStatusError as exc:
        detail = exc.response.text[:500]

        raise OllamaServiceError(
            f"Ollama خطای HTTP برگرداند: "
            f"{exc.response.status_code} - {detail}"
        ) from exc

    except httpx.HTTPError as exc:
        raise OllamaServiceError(
            f"ارتباط با Ollama برقرار نشد: {exc}"
        ) from exc

    except (ValueError, TypeError) as exc:
        raise OllamaServiceError(
            "پاسخ Ollama معتبر نبود."
        ) from exc


def _parse_response(raw: str) -> dict:
    data = json.loads(raw)

    if not isinstance(data, dict):
        raise ValueError("JSON root must be an object")

    corrected = data.get("corrected_text", "")
    summary = data.get("summary", "")
    tags = data.get("tags", [])
    questions = data.get("questions", [])

    if not isinstance(corrected, str):
        raise ValueError("corrected_text must be a string")

    if not isinstance(summary, str):
        raise ValueError("summary must be a string")

    if not isinstance(tags, list):
        raise ValueError("tags must be a list")

    if not isinstance(questions, list):
        raise ValueError("questions must be a list")

    return {
        "corrected_text": corrected.strip(),
        "summary": summary.strip(),
        "tags": [
            str(item).strip()
            for item in tags
            if str(item).strip()
        ][:5],
        "questions": [
            str(item).strip()
            for item in questions
            if str(item).strip()
        ][:3],
    }


async def generate_learning_materials(
    transcript: str,
    language: str = "auto",
) -> dict:

    if not transcript or not transcript.strip():
        raise ValueError("Transcript is empty")

    lang_code = (language or "auto").strip().lower()
    target_lang = LANG_NAMES.get(
        lang_code,
        LANG_NAMES["auto"],
    )

    is_long_text = len(transcript) > 2500

    if lang_code in ["ku", "ckb", "kmr"]:
        system = (
            "You are a Kurdish language editor (Sorani and Kurmanji). "
            "Fix phonetic transcription errors into proper Kurdish "
            "orthography. Preserve names and original meaning. "
            "Do NOT translate Kurdish into Persian or Arabic. "
            "Return ONLY valid JSON with these keys: "
            "corrected_text, summary, tags, questions. "
            "tags must contain 5 strings and questions must contain "
            "3 strings. Write strictly in Kurdish."
        )

        fallback_tag = "خاڵی گرنگ"
        fallback_q = "بابەتی سەرەکی ئەم بەشە چییە؟"

    elif lang_code == "en":
        system = (
            "You are an English academic editor. "
            "Fix phonetic speech-to-text errors without deleting "
            "names or changing the meaning. "
            "Return ONLY valid JSON with these keys: "
            "corrected_text, summary, tags, questions. "
            "tags must contain 5 strings and questions must contain "
            "3 strings. Write strictly in English."
        )

        fallback_tag = "Key Topic"
        fallback_q = (
            "What is the main concept discussed in this section?"
        )

    else:
        system = (
            f"You are an educational assistant specializing in "
            f"{target_lang}. "
            "Preserve the exact language of the transcript. "
            "Do not translate it. Correct phonetic errors and "
            "punctuation without deleting names. "
            "Return ONLY valid JSON with these keys: "
            "corrected_text, summary, tags, questions. "
            "tags must contain 5 strings and questions must contain "
            "3 strings."
        )

        fallback_tag = "نکته آموزشی"
        fallback_q = "مفهوم اصلی این بخش چیست؟"

    if is_long_text:
        sample_text = (
            transcript[:1500]
            + "\n...\n"
            + transcript[-1000:]
        )

        prompt = (
            f"Target Language: {target_lang}\n"
            "The transcript is long. Return an empty string for "
            "'corrected_text'. Generate a concise summary, "
            "5 short keyword tags, and 3 short review questions. "
            "Use the EXACT SAME language as the transcript. "
            "Return ONLY valid JSON.\n\n"
            f"{sample_text}"
        )

    else:
        prompt = (
            f"Target Language: {target_lang}\n"
            "Correct and punctuate the transcript without deleting "
            "names or sentences. Generate a concise educational "
            "summary, 5 short keyword tags, and 3 review questions. "
            "Use the EXACT SAME language as the transcript. "
            "Return ONLY valid JSON.\n\n"
            f"{transcript}"
        )

    last_error = None

    for attempt in range(2):

        current_prompt = prompt

        if attempt == 1:
            current_prompt = (
                f"Target Language: {target_lang}\n"
                "Your previous response was invalid or incomplete. "
                "Try again and return one COMPLETE valid JSON object. "
                "Do not use Markdown or text outside JSON. "
                "Keep the summary very short. "
                "Provide exactly 5 short tags and 3 short questions. "
                "Use these keys only: corrected_text, summary, "
                "tags, questions.\n"
            )

            if is_long_text:
                current_prompt += (
                    "Set corrected_text to an empty string.\n"
                )
            else:
                current_prompt += (
                    "Keep corrected_text faithful to the transcript.\n"
                )

            current_prompt += f"\n{prompt}"

        raw = await _ollama(current_prompt, system)

        try:
            data = _parse_response(raw)

            corrected = (
                data["corrected_text"] or transcript
            )

            summary = data["summary"]

            tags = data["tags"]
            questions = data["questions"]

            if not summary:
                summary = corrected[:300].strip()

                if len(corrected) > 300:
                    summary += "..."

            while len(tags) < 5:
                tags.append(
                    f"{fallback_tag} {len(tags) + 1}"
                )

            while len(questions) < 3:
                questions.append(fallback_q)

            return {
                "corrected_text": corrected,
                "summary": summary,
                "tags": tags,
                "questions": questions,
            }

        except (ValueError, TypeError) as exc:
            last_error = exc

    raise OllamaServiceError(
        f"خروجی Ollama پس از دو تلاش معتبر نبود: {last_error}"
    )
