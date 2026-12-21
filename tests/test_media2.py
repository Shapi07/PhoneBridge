import subprocess

from PIL import Image

from core.media import imageio_ffmpeg, inspect_media, preview


def test_heic(tmp_path):
    p = tmp_path / "photo.heic"
    Image.new("RGB", (256, 128), "red").save(p, format="HEIF")
    original = p.read_bytes()
    jpg = preview(p, tmp_path / "cache")
    with Image.open(jpg) as im:
        assert im.format == "JPEG" and im.size == (256, 128)
    assert p.read_bytes() == original
    assert inspect_media(p, tmp_path / "cache")[0].is_file()


def test_mov(tmp_path):
    p = tmp_path / "video.mov"
    subprocess.run(
        [
            imageio_ffmpeg.get_ffmpeg_exe(),
            "-loglevel",
            "error",
            "-f",
            "lavfi",
            "-i",
            "color=c=blue:s=640x360:d=1",
            "-c:v",
            "libx264",
            str(p),
        ],
        check=True,
    )
    jpg, info = inspect_media(p, tmp_path / "cache")
    assert jpg.stat().st_size and info["seconds"] == 1 and info["codec"] == "h264"
