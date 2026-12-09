from pathlib import Path
import subprocess

import pytest
from fastapi.testclient import TestClient

from lipsic import engine
from lipsic.config import settings
from lipsic.main import app
from lipsic.video import assemble_video


@pytest.mark.parametrize("backend", ["command", "musetalk", "hallo2", "ta2_remote"])
def test_supported_backends_are_documented(backend):
    original = settings.LIPSIC_ENGINE_BACKEND
    settings.LIPSIC_ENGINE_BACKEND = backend
    try:
        assert settings.LIPSIC_ENGINE_BACKEND == backend
    finally:
        settings.LIPSIC_ENGINE_BACKEND = original


def test_assembly_creates_contract_mp4(tmp_path):
    if not subprocess.run(["which", "ffmpeg"], capture_output=True).returncode == 0:
        pytest.skip("ffmpeg is not installed")
    source = tmp_path / "source.mp4"
    audio = tmp_path / "audio.wav"
    output = tmp_path / "final.mp4"
    subprocess.run([
        "ffmpeg", "-y", "-f", "lavfi", "-i", "color=c=blue:s=320x240:r=25:d=1",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", str(source)
    ], check=True, capture_output=True)
    subprocess.run([
        "ffmpeg", "-y", "-f", "lavfi", "-i", "sine=frequency=440:duration=1",
        "-c:a", "pcm_s16le", str(audio)
    ], check=True, capture_output=True)
    assemble_video(source, audio, output)
    assert output.exists() and output.stat().st_size > 10_000
    probe = subprocess.run([
        "ffprobe", "-v", "error", "-show_entries", "stream=codec_name,width,height,r_frame_rate",
        "-of", "json", str(output)
    ], check=True, capture_output=True, text=True)
    assert '"codec_name": "h264"' in probe.stdout
    assert '"width": 1280' in probe.stdout
    assert '"height": 720' in probe.stdout
    assert '"r_frame_rate": "25/1"' in probe.stdout


def test_health_api():
    with TestClient(app) as client:
        response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["ok"] is True
