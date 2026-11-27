import shutil
import subprocess

import pytest

from app.media import PermanentMediaError, make_thumbnail


def test_missing_input_is_permanent(tmp_path):
    with pytest.raises(PermanentMediaError):
        make_thumbnail(str(tmp_path / "nope.mp4"), str(tmp_path / "out.jpg"))


@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="ffmpeg not installed")
def test_makes_thumbnail_from_real_video(tmp_path):
    src = tmp_path / "in.mp4"
    subprocess.run(
        ["ffmpeg", "-y", "-f", "lavfi", "-i", "testsrc=duration=3:size=640x360:rate=10", str(src)],
        check=True, capture_output=True,
    )
    out = make_thumbnail(str(src), str(tmp_path / "thumb.jpg"))
    assert (tmp_path / "thumb.jpg").stat().st_size > 0
    assert out.endswith("thumb.jpg")
