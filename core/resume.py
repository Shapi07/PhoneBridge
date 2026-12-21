import asyncio
import hashlib
import re
import shutil
import time

import aiofiles
from fastapi import HTTPException, Request

from core.security import safe
from core.transfer import Transfer, digest

CHUNK = 4 * 1024 * 1024


def mount(b, auth):
    busy = set()
    receipts = {}
    started = {}

    @b.app.post("/resume")
    async def resume(
        r: Request,
        name: str,
        size: int,
        folder: str = "",
        offset: int = -1,
        discard: bool = False,
    ):
        key = auth(r)
        expected = r.headers.get("x-sha256", "")
        if not re.fullmatch("[0-9a-f]{64}", expected) or size < 1:
            raise HTTPException(400)
        if folder and not b.devices[key].get("storage"):
            raise HTTPException(403)
        try:
            target = b.lib.path((folder + "/" if folder else "") + safe(name))
            count = int(r.headers.get("content-length", "0"))
        except (ValueError, OSError):
            raise HTTPException(400)
        if not target.parent.is_dir():
            raise HTTPException(404)
        ident = hashlib.sha256(f"{target.name}:{size}:{expected}".encode()).hexdigest()
        tmp = target.with_name(".pb-" + ident + ".part")
        if tmp in busy:
            raise HTTPException(409)
        if (
            tmp.is_symlink()
            or tmp.is_junction()
            or (tmp.exists() and (not tmp.is_file() or tmp.stat().st_nlink > 1))
        ):
            raise HTTPException(400)
        token = r.headers.get("x-transfer", "")
        receipt = (key, tmp, token)
        if token and receipt in receipts:
            return size
        if discard:
            started.pop(receipt, None)
            tmp.unlink(missing_ok=True)
            return 0
        start = tmp.stat().st_size if tmp.exists() else 0
        if offset == -1:
            if start and time.time() - tmp.stat().st_mtime > 86400:
                tmp.unlink()
                return 0
            return start if start < size else 0
        if start == size and offset == 0:
            tmp.unlink()
            start = 0
        if start != offset:
            raise HTTPException(409)
        if not 0 < count <= min(CHUNK, size - start):
            raise HTTPException(400)
        if len(b.active) >= 4:
            raise HTTPException(429)
        if shutil.disk_usage(target.parent).free < size - start:
            raise HTTPException(507)
        busy.add(tmp)
        job = Transfer(b, key, target, size, "↓")
        if len(started) > 512:
            started.pop(next(iter(started)))
        job.start = started.setdefault(receipt, time.monotonic())
        job.done = start
        job.base = 0
        try:
            async with aiofiles.open(tmp, "ab") as f:
                async with asyncio.timeout(90):
                    async for chunk in r.stream():
                        job.check()
                        await f.write(chunk)
                        job.done += len(chunk)
            if job.done != start + count:
                raise HTTPException(400)
            if job.done == size:
                if await asyncio.to_thread(digest, tmp) != expected:
                    tmp.unlink()
                    raise HTTPException(422, "Integrity error")
                job.check()
                i = 0
                while True:
                    try:
                        tmp.rename(job.path)
                        break
                    except FileExistsError:
                        i += 1
                        job.path = target.with_name(
                            f"{target.stem} ({i}){target.suffix}"
                        )
                if token:
                    if len(receipts) >= 512:
                        receipts.pop(next(iter(receipts)))
                    receipts[receipt] = True
                started.pop(receipt, None)
                job.finish("OK", expected)
            return job.done
        except OSError as exc:
            raise HTTPException(507) from exc
        finally:
            busy.discard(tmp)
            if job in b.active:
                b.active.remove(job)
            if job.cancel:
                tmp.unlink(missing_ok=True)
