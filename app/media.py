"""FFmpeg step. Errors are split into transient (retry) and permanent (dead-letter now)."""
import shutil
import subprocess
from pathlib import Path


class MediaError(Exception):
    """Transient failure. Safe to retry."""


class PermanentMediaError(MediaError):
    """Retrying cannot help (missing input, no ffmpeg). Go straight to the dead-letter queue."""


def make_thumbnail(src: str, dst: str, at: str = "00:00:01") -> str:
    if shutil.which("ffmpeg") is None:
        raise PermanentMediaError("ffmpeg is not installed")
    if not Path(src).is_file():
        raise PermanentMediaError(f"input not found: {src}")

    Path(dst).parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg", "-y", "-ss", at, "-i", src,
        "-frames:v", "1", "-vf", "scale=320:-1", dst,
    ]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    except subprocess.TimeoutExpired as exc:
        raise MediaError("ffmpeg timed out") from exc

    if result.returncode != 0:
        raise MediaError(f"ffmpeg failed: {result.stderr[-300:]}")
    return dst
