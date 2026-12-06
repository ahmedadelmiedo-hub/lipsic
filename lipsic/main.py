from pathlib import Path
from uuid import uuid4
from fastapi import BackgroundTasks, FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from PIL import Image, UnidentifiedImageError
import shutil

from .config import settings
from .database import initialize, save_job, get_job, list_characters, save_character
from .models import utc_now
from .worker import run_job

app = FastAPI(
    title="Lipsic API",
    version="0.1.0",
    description="API-first audio-driven human presenter video pipeline.",
)


@app.on_event("startup")
def startup() -> None:
    settings.LIPSIC_DATA_DIR.mkdir(parents=True, exist_ok=True)
    settings.jobs_dir.mkdir(parents=True, exist_ok=True)
    settings.characters_dir.mkdir(parents=True, exist_ok=True)
    initialize()


async def _save_upload(upload: UploadFile, destination: Path, allowed: set[str]) -> None:
    suffix = Path(upload.filename or "").suffix.lower()
    if suffix not in allowed:
        raise HTTPException(415, f"Unsupported file extension: {suffix or '(none)'}")
    destination.parent.mkdir(parents=True, exist_ok=True)
    total = 0
    limit = settings.LIPSIC_MAX_UPLOAD_MB * 1024 * 1024
    with destination.open("wb") as target:
        while chunk := await upload.read(1024 * 1024):
            total += len(chunk)
            if total > limit:
                target.close()
                destination.unlink(missing_ok=True)
                raise HTTPException(413, "Upload exceeds configured size limit.")
            target.write(chunk)
    if total == 0:
        destination.unlink(missing_ok=True)
        raise HTTPException(400, "Uploaded file is empty.")


def _validate_image(path: Path) -> None:
    try:
        with Image.open(path) as img:
            img.verify()
    except (UnidentifiedImageError, OSError):
        path.unlink(missing_ok=True)
        raise HTTPException(415, "Portrait must be a valid image file.")


@app.get("/health")
def health():
    return {"ok": True, "service": "lipsic", "version": app.version}


@app.post("/v1/jobs", status_code=202)
async def create_job(
    background: BackgroundTasks,
    portrait: UploadFile = File(...),
    audio: UploadFile = File(...),
    script: str | None = Form(default=None),
):
    job_id = uuid4().hex
    root = settings.jobs_dir / job_id
    portrait_path = root / f"portrait{Path(portrait.filename or 'portrait.png').suffix.lower()}"
    audio_path = root / f"voice{Path(audio.filename or 'voice.wav').suffix.lower()}"
    await _save_upload(portrait, portrait_path, {".png", ".jpg", ".jpeg", ".webp"})
    _validate_image(portrait_path)
    await _save_upload(audio, audio_path, {".wav", ".mp3", ".m4a", ".aac", ".flac", ".ogg"})
    now = utc_now()
    record = {
        "id": job_id, "status": "queued", "progress": 0, "stage": "queued",
        "script": script, "portrait_path": str(portrait_path),
        "audio_path": str(audio_path), "output_path": None, "error": None,
        "created_at": now, "updated_at": now,
    }
    save_job(record)
    background.add_task(run_job, job_id)
    return {"job_id": job_id, "status": "queued", "status_url": f"/v1/jobs/{job_id}"}


@app.get("/v1/jobs/{job_id}")
def job_status(job_id: str):
    record = get_job(job_id)
    if not record:
        raise HTTPException(404, "Job not found.")
    record.pop("portrait_path", None)
    record.pop("audio_path", None)
    return record


@app.get("/v1/jobs/{job_id}/result")
def job_result(job_id: str):
    record = get_job(job_id)
    if not record:
        raise HTTPException(404, "Job not found.")
    if record["status"] != "completed" or not record["output_path"]:
        raise HTTPException(409, f"Video is not ready (status={record['status']}).")
    path = Path(record["output_path"])
    if not path.exists():
        raise HTTPException(410, "Result file is no longer available.")
    return FileResponse(path, media_type="video/mp4", filename=f"lipsic-{job_id}.mp4")


@app.get("/v1/characters")
def characters():
    return list_characters()


@app.post("/v1/characters", status_code=201)
async def create_character(name: str = Form(...), portrait: UploadFile = File(...)):
    character_id = uuid4().hex
    suffix = Path(portrait.filename or "portrait.png").suffix.lower()
    path = settings.characters_dir / f"{character_id}{suffix}"
    await _save_upload(portrait, path, {".png", ".jpg", ".jpeg", ".webp"})
    _validate_image(path)
    record = {"id": character_id, "name": name.strip(), "portrait_path": str(path), "created_at": utc_now()}
    if not record["name"]:
        path.unlink(missing_ok=True)
        raise HTTPException(400, "Character name is required.")
    save_character(record)
    return {"id": character_id, "name": record["name"], "created_at": record["created_at"]}
