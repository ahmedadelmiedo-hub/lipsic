"""Direct runner for the official Hallo2 long-duration inference pipeline.

Hallo2 is installed separately because its CUDA/PyTorch stack is intentionally isolated
from the lightweight Lipsic API environment. Model weights must already exist locally.
"""
from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

import yaml

from .config import settings


class Hallo2ConfigurationError(RuntimeError):
    pass


def _run_checked(command: list[str], *, cwd: Path, env: dict[str, str], timeout: int) -> subprocess.CompletedProcess:
    result = subprocess.run(command, cwd=str(cwd), env=env, capture_output=True, text=True, timeout=timeout)
    if result.returncode:
        details = (result.stderr or result.stdout or "No diagnostic output")[-8000:]
        raise RuntimeError(f"Hallo2 command failed ({result.returncode}): {details}")
    return result


def render_with_hallo2(portrait: Path, audio: Path, output_video: Path) -> None:
    root_value = settings.LIPSIC_HALLO2_ROOT.strip()
    if not root_value:
        raise Hallo2ConfigurationError(
            "LIPSIC_ENGINE_BACKEND=hallo2 requires LIPSIC_HALLO2_ROOT to point "
            "to a local checkout of fudan-generative-vision/hallo2."
        )

    root = Path(root_value).expanduser().resolve()
    script = root / "scripts" / "inference_long.py"
    config_path = Path(settings.LIPSIC_HALLO2_CONFIG).expanduser()
    if not config_path.is_absolute():
        config_path = root / config_path
    config_path = config_path.resolve()
    if not script.is_file():
        raise Hallo2ConfigurationError(f"Hallo2 inference script not found: {script}")
    if not config_path.is_file():
        raise Hallo2ConfigurationError(f"Hallo2 long-inference config not found: {config_path}")

    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise Hallo2ConfigurationError("FFmpeg is required to prepare 16 kHz WAV audio.")

    portrait = portrait.resolve()
    audio = audio.resolve()
    output_video.parent.mkdir(parents=True, exist_ok=True)
    work_dir = output_video.parent / "hallo2_work"
    work_dir.mkdir(parents=True, exist_ok=True)
    wav_path = work_dir / "driving_audio_16k_mono.wav"
    output_dir = work_dir / "output"
    output_dir.mkdir(parents=True, exist_ok=True)

    convert = subprocess.run(
        [ffmpeg, "-y", "-i", str(audio), "-vn", "-ac", "1", "-ar", "16000",
         "-c:a", "pcm_s16le", str(wav_path)],
        capture_output=True, text=True, timeout=60 * 20,
    )
    if convert.returncode or not wav_path.is_file() or wav_path.stat().st_size == 0:
        details = (convert.stderr or convert.stdout or "No FFmpeg diagnostic output")[-4000:]
        raise RuntimeError(f"Could not convert Fish Audio track to Hallo2 WAV input: {details}")

    with config_path.open("r", encoding="utf-8") as handle:
        config = yaml.safe_load(handle) or {}
    if not isinstance(config, dict):
        raise Hallo2ConfigurationError("Hallo2 config must contain a YAML mapping.")
    config["source_image"] = str(portrait)
    config["driving_audio"] = str(wav_path)
    config["save_path"] = str(output_dir)
    config["cache_path"] = str(work_dir / "cache")

    runtime_config = work_dir / "inference_long.yaml"
    with runtime_config.open("w", encoding="utf-8") as handle:
        yaml.safe_dump(config, handle, sort_keys=False, allow_unicode=True)

    python_executable = settings.LIPSIC_HALLO2_PYTHON.strip() or "python"
    env = os.environ.copy()
    existing_pythonpath = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = str(root) + (os.pathsep + existing_pythonpath if existing_pythonpath else "")
    env.setdefault("PYTHONUNBUFFERED", "1")

    cuda_check = _run_checked(
        [python_executable, "-c", "import torch; print('cuda' if torch.cuda.is_available() else 'cpu')"],
        cwd=root, env=env, timeout=60,
    )
    if cuda_check.stdout.strip().splitlines()[-1:] != ["cuda"]:
        raise Hallo2ConfigurationError(
            "Hallo2 did not detect a CUDA GPU in its Python environment. "
            "Install its pinned CUDA/PyTorch stack and run Lipsic on a GPU worker."
        )

    _run_checked(
        [python_executable, str(script), "--config", str(runtime_config),
         "--source_image", str(portrait), "--driving_audio", str(wav_path)],
        cwd=root, env=env, timeout=settings.LIPSIC_HALLO2_TIMEOUT_SECONDS,
    )

    generated = output_dir / "merge_video.mp4"
    if not generated.is_file() or generated.stat().st_size < 10_000:
        candidates = sorted(output_dir.glob("**/merge_video.mp4"), key=lambda p: p.stat().st_mtime, reverse=True)
        generated = candidates[0] if candidates else generated
    if not generated.is_file() or generated.stat().st_size < 10_000:
        raise RuntimeError(
            "Hallo2 finished without producing its expected merge_video.mp4. "
            f"Inspect runtime files under {work_dir}."
        )
    shutil.copy2(generated, output_video)
