import asyncio
import hashlib
import shutil
import tempfile
import time
from pathlib import Path

import aiofiles
from fastapi import HTTPException


def digest(path: Path) -> str:
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


class Transfer:
    def __init__(self, b, key, path, size, direction):
        self.b, self.key, self.path, self.size, self.direction = (
            b,
            key,
            path,
            size,
            direction,
        )
        self.start = time.monotonic()
        self.device = b.devices[key]
        self.done = 0
        self.cancel = False
        self.hash = hashlib.sha256()
        b.active.append(self)

    def check(self):
        if self.cancel or not self.b.valid(self.key):
            raise HTTPException(403, "Cancelled")

    def progress(self):
        rate = (self.done - getattr(self, "base", 0)) / max(
            0.001, time.monotonic() - self.start
        )
        return f"{self.direction} {self.path.name}   {100 * self.done / max(1, self.size):.0f}%   {rate / 1e6:.2f} MB/s   {(self.size - self.done) / max(1, rate):.0f} s"

    def finish(self, status, checksum=None):
        self.b.active.remove(self)
        if status == "OK":
            self.device["count"] += 1
            self.device["bytes"] += self.done
            if self.b.db and self.device.get("device_id"):
                self.b.db.query(
                    "UPDATE saved_devices SET files=files+1,bytes=bytes+? WHERE id=?",
                    self.done,
                    self.device["device_id"],
                )
        if self.b.db:
            self.b.db.query(
                "insert into history values(datetime('now','localtime'),?,?,?,?,?,?,?,?,?)",
                self.path.name,
                self.done,
                self.path.suffix,
                self.direction,
                self.device["name"],
                round(time.monotonic() - self.start, 2),
                status,
                str(self.path),
                checksum or self.hash.hexdigest(),
            )

    async def receive(self, request):
        tmp = None
        status = "Interrupted"
        try:
            if shutil.disk_usage(self.path.parent).free < self.size:
                raise HTTPException(507, "Disk full")
            with tempfile.NamedTemporaryFile(
                dir=self.path.parent, suffix=".part", delete=False
            ) as f:
                tmp = Path(f.name)
            async with aiofiles.open(tmp, "wb") as out:
                async with asyncio.timeout(60) as timer:
                    async for chunk in request.stream():
                        timer.reschedule(asyncio.get_running_loop().time() + 60)
                        self.check()
                        await out.write(chunk)
                        self.hash.update(chunk)
                        self.done += len(chunk)
            if (
                self.done != self.size
                or request.headers.get("x-sha256", self.hash.hexdigest())
                != self.hash.hexdigest()
                or await asyncio.to_thread(digest, tmp) != self.hash.hexdigest()
            ):
                raise HTTPException(422, "Integrity error")
            self.check()
            base = self.path
            i = 0
            while True:
                try:
                    tmp.rename(self.path)  # Windows refuses existing destinations
                    break
                except FileExistsError:
                    i += 1
                    self.path = base.with_name(f"{base.stem} ({i}){base.suffix}")
            status = "OK"
            return self.hash.hexdigest()
        except OSError as exc:
            raise HTTPException(507, "Cannot save file") from exc
        finally:
            if tmp:
                tmp.unlink(missing_ok=True)
            self.finish(status)

    async def stream(self):
        status = "Interrupted"
        try:
            async with aiofiles.open(self.path, "rb") as f:
                while chunk := await f.read(262144):
                    self.check()
                    self.done += len(chunk)
                    self.hash.update(chunk)
                    yield chunk
            if self.done == self.size:
                status = "OK"
        finally:
            self.finish(status)
