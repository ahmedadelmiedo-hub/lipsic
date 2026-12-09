"""MuseTalk 1.5 adapter with explicit runtime and output validation."""
from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path
from typing import Any

import yaml

from .config import settings


class MuseTalkConfigurationError(RuntimeError):
    pass


def _checked(command: list[str], *, cwd: Path, env: dict[str, str], timeout: int) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(command, cwd=str(cwd), env=env, capture_output=True, text=True, timeout=timeout)
    if result.returncode:
        detail = (result.stderr or result.stdout or "MuseTalk produced no diagnostic output")[-8000:]
        raise RuntimeError(f"MuseTalk command failed ({result.returncode}): {detail}")
    return result


def _find_mp4(root: Path, started_at: float) -> Path | None:
    candidates = [p for p in root.glob("**/*.mp4") if p.is_file() and p.stat().st_size >= 10_000 and p.stat().st_mtime >= started_at]
    return max(candidates, key=lambda p: p.stat().st_mtime) if candidates else None


def _write_config(source: Path, destination: Path, portrait: Path, audio: Path) -> None:
    config: dict[str, Any] = {}
    if source.is_file():
        loaded = yaml.safe_load(source.read_text(encoding="utf-8")) or {}
        if not isinstance(loaded, dict):
            raise MuseTalkConfigurationError("MuseTalk inference config must be a YAML mapping.")
        config.update(loaded)
    config["video_path"] = str(portrait)
    config["audio_path"] = str(audio)
    destination.write_text(yaml.safe_dump(config, sort_keys=False), encoding="utf-8")


def render_with_musetalk(portrait: Path, audio: Path, output_video: Path) -> None:
    root_value = settings.LIPSIC_MUSETALK_ROOT.strip()
    if not root_value:
        raise MuseTalkConfigurationError("LIPSIC_ENGINE_BACKEND=musetalk requires LIPSIC_MUSETALK_ROOT.")
    root = Path(root_value).expanduser().resolve()
    python = settings.LIPSIC_MUSETALK_PYTHON.strip() or "python"
    config_source = Path(settings.LIPSIC_MUSETALK_CONFIG).expanduser()
    if not config_source.is_absolute():
        config_source = root / config_source
    if not root.is_dir():
        raise MuseTalkConfigurationError(f"MuseTalk checkout not found: {root}")
    if not config_source.is_file():
        raise MuseTalkConfigurationError(f"MuseTalk config not found: {config_source}")
    if not shutil.which("ffmpeg"):
        raise MuseTalkConfigurationError("FFmpeg is required by MuseTalk and Lipsic assembly.")

    output_video.parent.mkdir(parents=True, exist_ok=True)
    work = output_video.parent / "musetalk_work"
    work.mkdir(parents=True, exist_ok=True)
    runtime_config = work / "inference.yaml"
    result_dir = work / "results"
    result_dir.mkdir(parents=True, exist_ok=True)
    _write_config(config_source, runtime_config, portrait.resolve(), audio.resolve())

    env = os.environ.copy()
    env.setdefault("PYTHONUNBUFFERED", "1")
    env.setdefault("CUDA_VISIBLE_DEVICES", "0")
    preflight = _checked(
        [python, "-c", "import torch; assert torch.cuda.is_available(), 'CUDA is unavailable'; print(torch.cuda.get_device_name(0)); print(torch.cuda.get_device_properties(0).total_memory)"],
        cwd=root, env=env, timeout=60,
    )
    memory_bytes = int(preflight.stdout.strip().splitlines()[-1])
    if memory_bytes < 4 * 1024**3:
        raise MuseTalkConfigurationError("MuseTalk preflight requires at least 4 GiB visible GPU memory.")
    started_at = __import__("time").time()
    command = [
        python, "-m", "scripts.inference",
        "--inference_config", str(runtime_config),
        "--result_dir", str(result_dir),
        "--unet_model_path", settings.LIPSIC_MUSETALK_UNET,
        "--unet_config", settings.LIPSIC_MUSETALK_UNET_CONFIG,
        "--version", settings.LIPSIC_MUSETALK_VERSION,
        "--ffmpeg_path", shutil.which("ffmpeg") or "ffmpeg",
    ]
    if settings.LIPSIC_MUSETALK_FLOAT16:
        command.append("--use_float16")
    _checked(command, cwd=root, env=env, timeout=settings.LIPSIC_MUSETALK_TIMEOUT_SECONDS)
    generated = _find_mp4(result_dir, started_at) or _find_mp4(work, started_at)
    if not generated:
        raise RuntimeError(f"MuseTalk finished without a valid MP4 under {work}.")
    shutil.copy2(generated, output_video)
