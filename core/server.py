import asyncio
import ipaddress
import secrets
import socket
import time
from pathlib import Path
from urllib.parse import parse_qs, quote

from fastapi import FastAPI, HTTPException, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles

from core.network import interfaces
from core.security import safe
from core.transfer import Transfer

WEB = Path(__file__).resolve().parents[1] / "web"


async def small(r):
    data = bytearray()
    async for chunk in r.stream():
        if len(data) + len(chunk) > 16384:
            raise HTTPException(413)
        data.extend(chunk)
    return data.decode(errors="replace")


class Bridge:
    def __init__(self, folder: Path, host: str, db=None, pin="", tls=False):
        self.folder, self.host, self.db = folder, host, db
        self.net = interfaces()[host.split(":")[0]]
        self.tls = tls
        self.origin = ("https://" if tls else "http://") + host
        self.devices = {}
        self.files = {}
        self.messages = []
        self.active = []
        self.blocked = set()
        self.pin = pin
        self.rotate()
        self.fail = []
        self.app = FastAPI(openapi_url=None)
        self.routes()

    def rotate(self):
        self.code = self.pin or f"{secrets.randbelow(1000000):06}"
        self.token = secrets.token_urlsafe(24)
        self.until = time.monotonic() + 300

    def valid(self, key, ip=None):
        d = self.devices.get(key)
        return (
            d
            and d["allowed"]
            and d["expires"] > time.monotonic()
            and (not ip or d["ip"] == ip)
            and d["ip"] not in self.blocked
        )

    def routes(self):
        app = self.app

        @app.middleware("http")
        async def guard(r: Request, call_next):
            ip = r.client.host
            if (
                r.headers.get("host") != self.host
                or ipaddress.ip_address(ip) not in self.net
                or ip in self.blocked
                or (r.method == "POST" and r.headers.get("origin") != self.origin)
            ):
                from fastapi.responses import Response

                return Response(status_code=403)
            res = await call_next(r)
            for k, v in {
                "Cache-Control": "no-store",
                "X-Content-Type-Options": "nosniff",
                "Content-Security-Policy": "default-src 'self'; connect-src 'self' "
                + ("wss://" if self.tls else "ws://")
                + self.host
                + "; frame-ancestors 'none'; base-uri 'none'; form-action 'self'",
                "Referrer-Policy": "same-origin",
            }.items():
                res.headers[k] = v
            return res

        @app.get("/")
        def home():
            return FileResponse(WEB / "index.html")

        app.mount("/web", StaticFiles(directory=WEB))

        @app.post("/pair")
        async def pair(r: Request):
            now = time.monotonic()
            self.fail = [t for t in self.fail if now - t < 60]
            if len(self.fail) >= 5 or len(self.devices) >= 16:
                raise HTTPException(429)
            if now >= self.until or r.headers.get("x-key") not in (
                self.token,
                self.code,
            ):
                self.fail.append(now)
                raise HTTPException(403)
            key = secrets.token_urlsafe(32)
            ua = r.headers.get("user-agent", "")
            kind = next(
                (t for t in ("iPhone", "iPad", "Android", "Windows") if t in ua),
                "Browser",
            )
            self.devices[key] = dict(
                ip=r.client.host,
                name=kind,
                kind=kind,
                allowed=False,
                expires=now + 120,
                count=0,
                bytes=0,
                time=time.strftime("%H:%M:%S"),
            )
            return key

        def auth(r, key=None):
            key = key or r.headers.get("x-key")
            if not self.valid(key, r.client.host):
                raise HTTPException(403)
            return key

        if self.db:
            from core.mobile import mount
            from core.storage import Library

            self.lib = Library(self.folder, self.db)
            mount(self, auth)
            from core.resume import mount as resume_routes

            resume_routes(self, auth)

        @app.post("/upload")
        async def upload(r: Request, name: str, folder: str = ""):
            key = auth(r)
            if len(self.active) >= 4:
                raise HTTPException(429)
            try:
                path = self.folder / safe(name)
                if self.db:
                    if folder and not self.devices[key].get("storage"):
                        raise HTTPException(403)
                    path = self.lib.path((folder + "/" if folder else "") + safe(name))
                size = int(r.headers["content-length"])
                if size < 0:
                    raise ValueError
            except (ValueError, KeyError):
                raise HTTPException(400)
            return await Transfer(self, key, path, size, "↓").receive(r)

        @app.post("/download-session")
        async def session(r: Request):
            from fastapi.responses import JSONResponse

            key = auth(r)
            response = JSONResponse(True)
            response.set_cookie(
                "pb_share",
                key,
                httponly=True,
                secure=self.tls,
                samesite="strict",
                path="/get/",
            )
            return response

        @app.get("/get/{ident}/{filename}")
        async def get_file(ident: str, filename: str, r: Request):
            key = auth(r, r.cookies.get("pb_share"))
            path = self.files.get(ident)
            if not path or not path.is_file() or path.name != filename:
                raise HTTPException(404)
            if "range" in r.headers:
                return FileResponse(
                    path, filename=filename, media_type="application/octet-stream"
                )
            return serve(key, path)

        @app.post("/get/{ident}")
        async def download(ident: str, r: Request):
            key = auth(r, parse_qs(await small(r)).get("key", [None])[0])
            path = self.files.get(ident)
            if not path or not path.is_file():
                raise HTTPException(404)
            return serve(key, path)

        def serve(key, path):
            if len(self.active) >= 4:
                raise HTTPException(429)
            job = Transfer(self, key, path, path.stat().st_size, "↑")
            return StreamingResponse(
                job.stream(),
                media_type="application/octet-stream",
                headers={
                    "Content-Length": str(job.size),
                    "Accept-Ranges": "bytes",
                    "Content-Disposition": "attachment; filename*=UTF-8''"
                    + quote(path.name),
                },
            )

        @app.post("/text")
        async def message(r: Request):
            auth(r)
            value = await small(r)
            key = auth(r)
            self.messages.append(self.devices[key]["name"] + " · " + value)
            self.messages = self.messages[-50:]

        @app.post("/bye")
        def bye(r: Request):
            self.devices.pop(auth(r), None)

        @app.websocket("/live")
        async def live(ws: WebSocket):
            if (
                ws.headers.get("origin") != self.origin
                or ws.headers.get("host") != self.host
            ):
                return await ws.close()
            await ws.accept()
            try:
                key = await asyncio.wait_for(ws.receive_text(), 8)
                while (
                    (d := self.devices.get(key))
                    and d["expires"] > time.monotonic()
                    and d["ip"] == ws.client.host
                ):
                    d["seen"] = time.monotonic()
                    data = {"pending": True}
                    if self.valid(key):
                        data = dict(
                            storage=bool(d.get("storage")),
                            albums=[
                                row[0]
                                for row in self.db.query("select name from albums")
                            ]
                            if self.db and d.get("storage")
                            else [],
                            pc=socket.gethostname(),
                            files={k: p.name for k, p in self.files.copy().items()},
                            messages=self.messages,
                            progress=[
                                j.progress() for j in self.active if j.key == key
                            ],
                        )
                    await ws.send_json(data)
                    await asyncio.sleep(0.6)
                await ws.close(4001)
            except (WebSocketDisconnect, TimeoutError, OSError):
                return
