from pathlib import Path
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker
from app.core.config import settings


def _database_url() -> str:
    url = settings.database_url
    if url in {"sqlite://", "sqlite:///:memory:"}:
        return url
    if url.startswith("sqlite:/// "):
        url = url.replace("sqlite:/// ", "sqlite:///", 1)
    if url.startswith("sqlite:///./"):
        db_path = (settings.project_base_dir / url.removeprefix("sqlite:///./")).resolve()
        db_path.parent.mkdir(parents=True, exist_ok=True)
        return f"sqlite:///{db_path.as_posix()}"
    if url.startswith("sqlite:///") and not url.startswith("sqlite:////"):
        raw_path = url.removeprefix("sqlite:///")
        db_path = Path(raw_path)
        if not db_path.is_absolute():
            db_path = settings.project_base_dir / db_path
        db_path = db_path.resolve()
        db_path.parent.mkdir(parents=True, exist_ok=True)
        return f"sqlite:///{db_path.as_posix()}"
    return url


DATABASE_URL = _database_url()
connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=connect_args, future=True, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
