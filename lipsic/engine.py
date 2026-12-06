"""Adapter contract for a separately installed audio-driven portrait animation model."""
import os
import shlex
import subprocess
from pathlib import Path
from .config import settings


class EngineNotConfigured(RuntimeError):
    pass


def render_presenter(portrait: Path, audio: Path, output_video: Path) -> None:
    command = settings.LIPSIC_ENGINE_COMMAND.strip()
    if not command:
        raise EngineNotConfigured(
            "No animation backend configured. Set LIPSIC_ENGINE_COMMAND to an adapter "
            "that follows docs/engine-adapter.md. The API and job pipeline are installed, "
            "but no pretrained animation model is bundled."
        )

    args = shlex.split(command, posix=os.name != "nt")
    args += [
        "--portrait", str(portrait.resolve()),
        "--audio", str(audio.resolve()),
        "--output", str(output_video.resolve()),
        "--width", str(settings.LIPSIC_OUTPUT_WIDTH),
        "--height", str(settings.LIPSIC_OUTPUT_HEIGHT),
        "--fps", str(settings.LIPSIC_FPS),
    ]
    completed = subprocess.run(args, capture_output=True, text=True, timeout=60 * 60)
    if completed.returncode != 0:
        detail = (completed.stderr or completed.stdout)[-4000:]
        raise RuntimeError(f"Animation backend failed ({completed.returncode}): {detail}")
    if not output_video.exists() or output_video.stat().st_size < 10_000:
        raise RuntimeError("Animation backend returned without a valid video file.")
