# ClassYar Backend

FastAPI backend for Persian classroom-audio processing:
- User registration/login with JWT
- Audio upload and per-user ownership
- FFmpeg noise reduction
- Faster-Whisper transcription
- Asynchronous HTTPX connection to Ollama for proofreading, summary, 5 tags and 3 review questions
- PDF and DOCX export
- Per-user history and protected downloads
- SQLite database by default

## Windows setup

1. Install Python 3.12, FFmpeg and Ollama.
2. Make sure `ffmpeg -version` and `ollama list` work in CMD.
3. Run `install.bat`.
4. Edit `.env`:
   - Set a random `SECRET_KEY` of at least 32 characters. Authentication is intentionally disabled until this placeholder is replaced.
   - `WHISPER_MODEL_PATH` is optional. Leave it blank to use `WHISPER_MODEL` (default: `medium`) or set a machine-specific local model folder in `.env`. Do not put another computer’s absolute path in shared source code.
   - Confirm `OLLAMA_MODEL` exists (`ollama list`).
5. Start Ollama (`ollama serve`, if it is not already running).
6. Run `run.bat`.
7. Open http://127.0.0.1:8001/docs

## API overview

- `POST /api/auth/register` JSON `{ "email": "...", "password": "..." }`
- `POST /api/auth/login` form fields `username` (email), `password`; returns JWT
- `GET /api/auth/me`
- `POST /api/audio/upload` multipart field `file` (Bearer token required)
- `GET /api/history`
- `GET /api/history/{job_id}`
- `GET /api/history/{job_id}/download?format=pdf` (or `docx`)
- `GET /api/history/{job_id}/audio`
- `GET /health`

PDF and DOCX exports are generated on demand and saved in each user’s private exports folder. Persian right-to-left formatting is enabled; PDF uses Arial/Tahoma on Windows when available.

The upload endpoint processes synchronously. A long audio file can take time; keep the request open.
All history, audio, and export routes verify ownership using the authenticated user's ID.

## React integration

Use `Authorization: Bearer <access_token>` for protected endpoints.
For login, send `application/x-www-form-urlencoded` with `username` and `password`.
For upload, send `FormData` with key `file`.

CORS defaults to localhost:3000 and localhost:5173. Add your frontend origin to `.env`.

## Important notes

- This is a development-ready MVP foundation, not a production deployment. Before public deployment add HTTPS, rate limiting, malware scanning, background job processing, backups, monitoring, and secret management.
- Audio files and generated exports are stored under `storage/`; do not expose this folder as a public static directory.
- Passwords are hashed; JWT secret must be changed before use.
- FFmpeg filter `afftdn` is used for noise reduction. If your audio sounds worse, tune the filter in `app/services/audio_service.py`.
