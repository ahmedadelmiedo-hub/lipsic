import traceback
from pathlib import Path
from .config import settings
from .database import get_job, save_job
from .models import utc_now
from .engine import render_presenter
from .video import assemble_video


def _update(job_id: str, **changes) -> None:
    job = get_job(job_id)
    if not job:
        return
    job.update(changes)
    job["updated_at"] = utc_now()
    save_job(job)


def run_job(job_id: str) -> None:
    job = get_job(job_id)
    if not job:
        return
    root = settings.jobs_dir / job_id
    intermediate = root / "presenter_raw.mp4"
    output = root / "final.mp4"
    try:
        _update(job_id, status="processing", stage="animation", progress=10, error=None)
        render_presenter(Path(job["portrait_path"]), Path(job["audio_path"]), intermediate)
        _update(job_id, stage="assembly", progress=75)
        assemble_video(intermediate, Path(job["audio_path"]), output)
        if not output.exists() or output.stat().st_size == 0:
            raise RuntimeError("Final MP4 was not created.")
        _update(job_id, status="completed", stage="completed", progress=100, output_path=str(output))
    except Exception as exc:
        _update(
            job_id, status="failed", stage="failed",
            error=f"{type(exc).__name__}: {exc}"[-5000:],
        )
        (root / "failure.txt").write_text(traceback.format_exc(), encoding="utf-8")
