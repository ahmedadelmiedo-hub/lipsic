"""Client adapter for a separately hosted TA2.0 CUDA worker."""
from pathlib import Path
import httpx

from .config import settings


def render_with_remote_ta2(portrait: Path, audio: Path, output_video: Path) -> None:
    base_url = settings.LIPSIC_GPU_WORKER_URL.strip().rstrip("/")
    token = settings.LIPSIC_GPU_WORKER_TOKEN.strip()
    if not base_url or not token:
        raise RuntimeError(
            "ta2_remote requires LIPSIC_GPU_WORKER_URL and LIPSIC_GPU_WORKER_TOKEN."
        )
    portrait = portrait.resolve()
    audio = audio.resolve()
    output_video.parent.mkdir(parents=True, exist_ok=True)
    timeout = httpx.Timeout(
        settings.LIPSIC_GPU_WORKER_TIMEOUT_SECONDS,
        connect=30.0,
        read=settings.LIPSIC_GPU_WORKER_TIMEOUT_SECONDS,
        write=300.0,
        pool=30.0,
    )
    with portrait.open("rb") as image_file, audio.open("rb") as audio_file:
        response = httpx.post(
            f"{base_url}/v1/render",
            headers={"Authorization": f"Bearer {token}"},
            files={
                "portrait": (portrait.name, image_file),
                "audio": (audio.name, audio_file),
            },
            data={"prompt": "The character is speaking naturally and moderately."},
            timeout=timeout,
        )
    if response.status_code != 200:
        detail = response.text[-6000:]
        raise RuntimeError(f"TA2 GPU worker returned HTTP {response.status_code}: {detail}")
    if not response.headers.get("content-type", "").startswith("video/mp4"):
        raise RuntimeError("TA2 GPU worker did not return an MP4 response.")
    if len(response.content) < 10_000:
        raise RuntimeError("TA2 GPU worker returned an empty or invalid MP4.")
    output_video.write_bytes(response.content)
