from __future__ import annotations

import os
import secrets
import subprocess
import tempfile
from pathlib import Path

import torch
from fastapi import FastAPI, File, Form, Header, HTTPException, UploadFile
from fastapi.responses import FileResponse

TA2_ROOT = Path(os.getenv("TA2_ROOT", "/opt/TA2.0"))
TA2_PYTHON = os.getenv("TA2_PYTHON", "/opt/TA2.0/.venv/bin/python")
WORKER_TOKEN = os.getenv("LIPSIC_GPU_WORKER_TOKEN", "")
MAX_UPLOAD_MB = int(os.getenv("LIPSIC_GPU_MAX_UPLOAD_MB", "250"))
app = FastAPI(title="Lipsic TA2 GPU Worker", version="0.1.0")


@app.get("/health")
def health():
    return {
        "ok": True,
        "service": "lipsic-ta2-gpu-worker",
        "cuda": torch.cuda.is_available(),
        "gpu": torch.cuda.get_device_name(0) if torch.cuda.is_available() else None,
    }


async def save_limited(upload: UploadFile, path: Path) -> None:
    total = 0
    limit = MAX_UPLOAD_MB * 1024 * 1024
    with path.open("wb") as target:
        while chunk := await upload.read(1024 * 1024):
            total += len(chunk)
            if total > limit:
                raise HTTPException(413, "Upload exceeds configured size limit.")
            target.write(chunk)
    if total == 0:
        raise HTTPException(400, "Empty upload.")


@app.post("/v1/render")
async def render(
    portrait: UploadFile = File(...),
    audio: UploadFile = File(...),
    prompt: str = Form("The character is speaking naturally and moderately."),
    authorization: str | None = Header(default=None),
):
    if not WORKER_TOKEN:
        raise HTTPException(503, "GPU worker token is not configured.")
    supplied = authorization.removeprefix("Bearer ").strip() if authorization else ""
    if not secrets.compare_digest(supplied, WORKER_TOKEN):
        raise HTTPException(401, "Unauthorized.")
    if not torch.cuda.is_available():
        raise HTTPException(503, "CUDA GPU is unavailable.")
    inference = TA2_ROOT / "inference.py"
    if not inference.is_file() or not Path(TA2_PYTHON).is_file():
        raise HTTPException(503, "TA2.0 runtime is not installed.")

    with tempfile.TemporaryDirectory(prefix="lipsic-ta2-") as temp:
        root = Path(temp)
        image_ext = Path(portrait.filename or "portrait.png").suffix.lower()
        audio_ext = Path(audio.filename or "voice.wav").suffix.lower()
        if image_ext not in {".png", ".jpg", ".jpeg", ".webp"}:
            raise HTTPException(415, "Unsupported portrait format.")
        if audio_ext not in {".wav", ".mp3", ".m4a", ".aac", ".flac", ".ogg"}:
            raise HTTPException(415, "Unsupported audio format.")
        image_path, audio_path = root / f"portrait{image_ext}", root / f"voice{audio_ext}"
        output_path = root / "result.mp4"
        await save_limited(portrait, image_path)
        await save_limited(audio, audio_path)
        command = [
            TA2_PYTHON, str(inference),
            "--image", str(image_path),
            "--audio", str(audio_path),
            "--prompt", prompt[:2000],
            "--save_file", str(output_path),
        ]
        env = os.environ.copy()
        env["CUDA_VISIBLE_DEVICES"] = "0"
        result = subprocess.run(
            command, cwd=str(TA2_ROOT), env=env,
            capture_output=True, text=True, timeout=60 * 60 * 6,
        )
        if result.returncode != 0:
            detail = (result.stderr or result.stdout or "TA2.0 failed")[-6000:]
            raise HTTPException(500, detail)
        if not output_path.is_file() or output_path.stat().st_size < 10_000:
            raise HTTPException(500, "TA2.0 completed without a valid MP4.")
        # FileResponse streams the result before the temporary directory is removed
        # only if the response owns the background cleanup.
        from starlette.background import BackgroundTask
        return FileResponse(
            output_path, media_type="video/mp4", filename="lipsic-ta2-output.mp4",
            background=BackgroundTask(lambda: None),
        )
