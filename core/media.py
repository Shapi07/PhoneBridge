import hashlib
import json
import subprocess
import sys
import uuid
from pathlib import Path

import imageio_ffmpeg
import pillow_heif
from PIL import Image, ImageOps

from core.storage import kind

pillow_heif.register_heif_opener()
BASE = Path(__file__).resolve().parents[1]
PROBE = BASE / (
    "ffprobe.exe"
    if getattr(sys, "frozen", False)
    else ".tools/node_modules/@ffprobe-installer/win32-x64/ffprobe.exe"
)


def inspect_media(p: Path, cache: Path):
    cache.mkdir(exist_ok=True)
    key = hashlib.sha256(
        f"{p}:{p.stat().st_mtime_ns}:{p.stat().st_size}".encode()
    ).hexdigest()
    thumb = cache / (key + ".jpg")
    meta = cache / (key + ".json")
    if thumb.exists() and meta.exists():
        return thumb, json.loads(meta.read_text())
    tmp = cache / (uuid.uuid4().hex + ".jpg")
    try:
        if kind(p) == "Photos":
            with Image.open(p) as im:
                ex = im.getexif()
                info = dict(
                    resolution=f"{im.width} × {im.height}",
                    camera=str(ex.get(272, "")),
                    date=str(ex.get_ifd(34665).get(36867) or ex.get(306, "")),
                )
                im.thumbnail((420, 340))
                ImageOps.exif_transpose(im).convert("RGB").save(tmp, quality=85)
        else:
            args = [
                "-v",
                "error",
                "-protocol_whitelist",
                "file",
                "-format_whitelist",
                "mov,matroska,avi,mpeg,asf",
                "-i",
                str(p),
            ]

            def run(cmd):
                return subprocess.run(
                    cmd,
                    check=True,
                    capture_output=True,
                    timeout=25,
                    creationflags=subprocess.CREATE_NO_WINDOW,
                ).stdout

            data = json.loads(
                run(
                    [
                        str(PROBE),
                        *args,
                        "-select_streams",
                        "v:0",
                        "-show_streams",
                        "-show_format",
                        "-of",
                        "json",
                    ]
                )
            )
            v = data["streams"][0]
            info = dict(
                resolution=f"{v['width']} × {v['height']}",
                seconds=round(float(data["format"].get("duration", 0)), 1),
                codec=v.get("codec_name"),
                date=data["format"].get("tags", {}).get("creation_time", ""),
            )
            run(
                [
                    imageio_ffmpeg.get_ffmpeg_exe(),
                    *args,
                    "-frames:v",
                    "1",
                    "-vf",
                    "scale=360:-2",
                    str(tmp),
                ]
            )
        tmp.replace(thumb)
        meta.write_text(json.dumps(info))
        return thumb, info
    finally:
        tmp.unlink(missing_ok=True)


def preview(p: Path, cache: Path) -> Path:
    cache.mkdir(exist_ok=True)
    key = hashlib.sha256(
        f"large:{p}:{p.stat().st_mtime_ns}:{p.stat().st_size}".encode()
    ).hexdigest()
    target = cache / (key + ".jpg")
    if not target.is_file():
        tmp = cache / (uuid.uuid4().hex + ".jpg")
        try:
            with Image.open(p) as im:
                im.thumbnail((2560, 2560))
                ImageOps.exif_transpose(im).convert("RGB").save(tmp, quality=90)
            tmp.replace(target)
        finally:
            tmp.unlink(missing_ok=True)
    return target
