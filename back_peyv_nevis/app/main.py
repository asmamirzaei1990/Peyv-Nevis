from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.db import Base, engine
from app.routers import auth, audio
from sqlalchemy import inspect, text

settings.storage_path.mkdir(parents=True, exist_ok=True)
Base.metadata.create_all(bind=engine)

# Lightweight SQLite migration for databases created by earlier project versions.
with engine.begin() as connection:
    columns = {column["name"] for column in inspect(engine).get_columns("audio_jobs")}
    if "language" not in columns:
        connection.execute(text("ALTER TABLE audio_jobs ADD COLUMN language VARCHAR(20) NOT NULL DEFAULT 'auto'"))

app = FastAPI(
    title="ClassYar API",
    description="سامانه پردازش هوشمند صوت کلاس و تولید محتوای آموزشی",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(audio.router)

# Compatibility routes used by the supplied React frontend (without the /api prefix).
app.add_api_route("/auth/register", auth.register, methods=["POST"], include_in_schema=False)
app.add_api_route("/auth/login", auth.login, methods=["POST"], include_in_schema=False)
app.add_api_route("/auth/me", auth.me, methods=["GET"], include_in_schema=False)
app.add_api_route("/process", audio.upload_audio, methods=["POST"], include_in_schema=False)
app.add_api_route("/history", audio.history, methods=["GET"], include_in_schema=False)
app.add_api_route("/history/{job_id}", audio.history_detail, methods=["GET"], include_in_schema=False)
app.add_api_route("/history/{job_id}", audio.edit_transcript, methods=["PATCH"], include_in_schema=False)
app.add_api_route("/history/{job_id}", audio.delete_job, methods=["DELETE"], include_in_schema=False)
app.add_api_route("/fact-check", audio.fact_check, methods=["POST"], include_in_schema=False)

@app.get("/")
def root():
    return {"message": "ClassYar API is running", "docs": "/docs"}

@app.get("/health")
def health():
    return {"status": "ok", "app": settings.app_name}
