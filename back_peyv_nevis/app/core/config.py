from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_BASE_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    app_name: str = "ClassYar"
    secret_key: str = "CHANGE_ME"
    database_url: str = "sqlite:///./storage/classyar.db"
    storage_dir: str = "./storage"
    whisper_model: str = "small"
    whisper_device: str = "cpu"
    whisper_compute_type: str = "int8"
    whisper_model_path: str = ""
    whisper_cpu_threads: int = 8
    ollama_url: str = "http://localhost:11434"
    ollama_model: str = "qwen2.5:3b"
    max_upload_mb: int = 500
    max_audio_duration_seconds: int = 900
    ffmpeg_timeout_seconds: int = 900
    cors_origins: str = "http://localhost:3000,http://localhost:5173"

    model_config = SettingsConfigDict(env_file=PROJECT_BASE_DIR / ".env", env_file_encoding="utf-8", extra="ignore")

    @property
    def project_base_dir(self) -> Path:
        return PROJECT_BASE_DIR

    @property
    def storage_path(self) -> Path:
        path = Path(self.storage_dir).expanduser()
        if not path.is_absolute():
            path = PROJECT_BASE_DIR / path
        return path.resolve()

    @property
    def allowed_origins(self) -> list[str]:
        return [x.strip() for x in self.cors_origins.split(",") if x.strip()]


settings = Settings()
