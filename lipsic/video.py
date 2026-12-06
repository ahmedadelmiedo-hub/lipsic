import shutil
import subprocess
from pathlib import Path
from .config import settings


def assemble_video(presenter_video: Path, audio: Path, output: Path) -> None:
    """Mux final voice track and normalize output dimensions/fps."""
    output.parent.mkdir(parents=True, exist_ok=True)
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("FFmpeg is required but was not found on PATH.")

    background = Path(settings.LIPSIC_STUDIO_BACKGROUND) if settings.LIPSIC_STUDIO_BACKGROUND else None
    if background and background.exists():
        # Scale the fixed studio image and place the generated presenter over it.
        cmd = [
            ffmpeg, "-y", "-loop", "1", "-i", str(background),
            "-i", str(presenter_video), "-i", str(audio),
            "-filter_complex",
            f"[0:v]scale={settings.LIPSIC_OUTPUT_WIDTH}:{settings.LIPSIC_OUTPUT_HEIGHT},setsar=1[bg];"
            f"[1:v]scale={settings.LIPSIC_OUTPUT_WIDTH}:{settings.LIPSIC_OUTPUT_HEIGHT}:force_original_aspect_ratio=decrease,"
            f"setsar=1[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2:shortest=1[v]",
            "-map", "[v]", "-map", "2:a:0", "-r", str(settings.LIPSIC_FPS),
            "-c:v", "libx264", "-preset", "medium", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart",
            str(output),
        ]
    else:
        cmd = [
            ffmpeg, "-y", "-i", str(presenter_video), "-i", str(audio),
            "-map", "0:v:0", "-map", "1:a:0",
            "-vf", f"scale={settings.LIPSIC_OUTPUT_WIDTH}:{settings.LIPSIC_OUTPUT_HEIGHT}:force_original_aspect_ratio=decrease,"
                   f"pad={settings.LIPSIC_OUTPUT_WIDTH}:{settings.LIPSIC_OUTPUT_HEIGHT}:(ow-iw)/2:(oh-ih)/2,setsar=1",
            "-r", str(settings.LIPSIC_FPS), "-c:v", "libx264", "-preset", "medium",
            "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
            "-shortest", "-movflags", "+faststart", str(output),
        ]
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=60 * 30)
    if result.returncode:
        raise RuntimeError(f"FFmpeg assembly failed: {(result.stderr or '')[-3000:]}")
