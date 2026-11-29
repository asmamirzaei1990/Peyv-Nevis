from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.db import Base, engine
from app.routers import auth, audio

settings.storage_path.mkdir(parents=True, exist_ok=True)
Base.metadata.create_all(bind=engine)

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

@app.get("/")
def root():
    return {"message": "ClassYar API is running", "docs": "/docs"}

@app.get("/health")
def health():
    return {"status": "ok", "app": settings.app_name}
