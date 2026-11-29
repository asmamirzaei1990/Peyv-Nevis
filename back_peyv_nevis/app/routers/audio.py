import json
import uuid
from pathlib import Path, PureWindowsPath
from pydantic import BaseModel
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from starlette.concurrency import run_in_threadpool
from sqlalchemy.orm import Session
from app.core.config import settings
from app.db import get_db
from app.models import AudioJob, User
from app.security import get_current_user
from app.services.audio_service import denoise_audio
from app.services.whisper_service import transcribe_audio
from app.services.nlp_service import generate_learning_materials
from app.services.export_service import create_pdf, create_docx

router = APIRouter(prefix="/api", tags=["Audio and history"])
ALLOWED_EXTENSIONS = {".mp3", ".wav", ".m4a", ".mp4", ".mpeg", ".mpga", ".webm", ".ogg", ".flac"}
ALLOWED_LANGUAGES = {"auto", "fa", "en", "ku", "ckb", "kmr"}


class EditTranscriptRequest(BaseModel):
    corrected_text: str


def _job_detail(job):
    return {
        "id": job.id,
        "original_filename": job.original_filename,
        "status": job.status,
        "summary": job.summary,
        "tags": json.loads(job.tags_json or "[]"),
        "questions": json.loads(job.questions_json or "[]"),
        "transcript": job.transcript,
        "corrected_text": job.corrected_text,
        "error_message": job.error_message,
        "created_at": job.created_at,
    }


def _owned_job(job_id: int, user: User, db: Session):
    job = db.query(AudioJob).filter(AudioJob.id == job_id, AudioJob.user_id == user.id).first()
    if not job:
        raise HTTPException(404, "این پردازش پیدا نشد.")
    return job


@router.post("/audio/upload")
async def upload_audio(
    file: UploadFile = File(...),
    language: str = Form("auto"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    lang = (language or "auto").strip().lower()
    if lang not in ALLOWED_LANGUAGES:
        lang = "auto"

    raw_name = (file.filename or "audio").replace("\\", "/")
    original_name = Path(raw_name).name or PureWindowsPath(file.filename or "audio").name or "audio"
    ext = Path(original_name).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(415, "فرمت فایل صوتی پشتیبانی نمی‌شود.")

    user_dir = settings.storage_path / "users" / str(user.id)
    uploads_dir = user_dir / "uploads"
    processed_dir = user_dir / "processed"
    uploads_dir.mkdir(parents=True, exist_ok=True)
    processed_dir.mkdir(parents=True, exist_ok=True)

    job_key = uuid.uuid4().hex
    source = uploads_dir / f"{job_key}{ext}"
    processed = processed_dir / f"{job_key}.wav"
    max_bytes = settings.max_upload_mb * 1024 * 1024
    size = 0

    try:
        with source.open("wb") as out:
            while chunk := await file.read(1024 * 1024):
                size += len(chunk)
                if size > max_bytes:
                    out.close()
                    source.unlink(missing_ok=True)
                    raise HTTPException(413, f"حجم فایل نباید بیشتر از {settings.max_upload_mb} مگابایت باشد.")
                out.write(chunk)
    finally:
        await file.close()

    if size == 0:
        source.unlink(missing_ok=True)
        raise HTTPException(400, "فایل خالی است.")

    job = AudioJob(user_id=user.id, original_filename=original_name, audio_path=str(source), status="processing")
    db.add(job)
    db.commit()
    db.refresh(job)

    try:
        await run_in_threadpool(denoise_audio, source, processed)
        whisper_res = await run_in_threadpool(transcribe_audio, processed, lang)
        transcript = whisper_res["text"]
        detected_lang = whisper_res.get("language", lang)

        job.transcript = transcript
        target_nlp_lang = detected_lang if lang == "auto" else lang
        result = await generate_learning_materials(transcript, language=target_nlp_lang)

        job.corrected_text = result["corrected_text"]
        job.summary = result["summary"]
        job.tags_json = json.dumps(result["tags"], ensure_ascii=False)
        job.questions_json = json.dumps(result["questions"], ensure_ascii=False)
        job.status = "completed"
        db.commit()
        db.refresh(job)

        detail = _job_detail(job)
        detail["detected_language"] = detected_lang
        return detail
    except HTTPException as exc:
        job.status = "failed"
        job.error_message = str(exc.detail)[:4000]
        db.commit()
        raise
    except Exception as exc:
        job.status = "failed"
        job.error_message = str(exc)[:4000]
        db.commit()
        raise HTTPException(500, f"پردازش ناموفق بود. شناسه پردازش: {job.id}. خطا: {str(exc)[:700]}") from exc
    finally:
        processed.unlink(missing_ok=True)


@router.put("/history/{job_id}/edit")
def edit_transcript(
    job_id: int,
    payload: EditTranscriptRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    job = _owned_job(job_id, user, db)
    job.corrected_text = payload.corrected_text.strip()
    db.commit()

    feedback_file = settings.storage_path / "anonymized_feedback.jsonl"
    record = {"raw_whisper": job.transcript, "human_corrected": job.corrected_text}
    with feedback_file.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")

    return {"status": "updated", "corrected_text": job.corrected_text}


@router.delete("/history/{job_id}")
def delete_job(job_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    job = _owned_job(job_id, user, db)
    Path(job.audio_path).unlink(missing_ok=True)
    db.delete(job)
    db.commit()
    return {"status": "deleted", "id": job_id}


@router.get("/history")
def history(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    jobs = db.query(AudioJob).filter(AudioJob.user_id == user.id).order_by(AudioJob.created_at.desc()).all()
    return [
        {
            "id": j.id,
            "original_filename": j.original_filename,
            "status": j.status,
            "summary": j.summary,
            "tags": json.loads(j.tags_json or "[]"),
            "created_at": j.created_at,
        }
        for j in jobs
    ]


@router.get("/history/{job_id}")
def history_detail(job_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return _job_detail(_owned_job(job_id, user, db))


@router.get("/history/{job_id}/audio")
def download_audio(job_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    job = _owned_job(job_id, user, db)
    path = Path(job.audio_path)
    if not path.exists():
        raise HTTPException(404, "فایل صوتی موجود نیست.")
    return FileResponse(path, filename=job.original_filename)


@router.get("/history/{job_id}/download")
def download_export(job_id: int, format: str = "pdf", user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    job = _owned_job(job_id, user, db)
    if job.status != "completed":
        raise HTTPException(409, "خروجی این پردازش هنوز آماده نیست.")
    if format not in {"pdf", "docx"}:
        raise HTTPException(400, "فرمت باید pdf یا docx باشد.")
    export_dir = settings.storage_path / "users" / str(user.id) / "exports"
    path = export_dir / f"job_{job.id}.{format}"
    if format == "pdf":
        create_pdf(job, path)
        media_type = "application/pdf"
    else:
        create_docx(job, path)
        media_type = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    return FileResponse(path, media_type=media_type, filename=f"peyv_nevis_{job.id}.{format}")
