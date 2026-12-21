from fastapi import HTTPException, Request, Response
from fastapi.responses import FileResponse

from core.media import inspect_media
from core.media import preview as make_preview
from core.storage import kind


def mount(b, auth):
    lib = b.lib

    def access(r, path, media=False):
        key = auth(r, r.cookies.get("pb") if media else None)
        if not b.devices[key].get("storage"):
            raise HTTPException(403)
        try:
            return lib.path(path)
        except (ValueError, OSError):
            raise HTTPException(400)

    @b.app.post("/list")
    def listing(
        r: Request,
        response: Response,
        path: str = "",
        search: str = "",
        tag: str = "",
        page: int = 0,
    ):
        folder = access(r, path)
        response.set_cookie(
            "pb", auth(r), secure=b.tls, httponly=True, samesite="strict"
        )
        tags = {}
        for p, t in lib.db.query("select * from tags"):
            tags.setdefault(p, []).append(t)
        rows = []
        if not folder.is_dir():
            raise HTTPException(404)
        for p in lib.scan(folder, bool(search or tag)):
            labels = tags.get(str(p), [])
            if search.casefold() in p.name.casefold() and (not tag or tag in labels):
                rows.append((lib.rel(p), kind(p), labels))
        rows.sort(key=lambda x: (x[1] != "Folders", x[0].lower()))
        return rows[page * 40 : page * 40 + 40]

    @b.app.post("/mkdir")
    def mkdir(r: Request, path: str):
        p = access(r, path)
        try:
            p.mkdir()
        except OSError:
            raise HTTPException(409)

    @b.app.get("/media")
    def media(
        r: Request,
        path: str,
        thumb: bool = False,
        save: bool = False,
        preview: bool = False,
    ):
        p = access(r, path, True)
        if not p.is_file():
            raise HTTPException(404)
        if save:
            return FileResponse(
                p, filename=p.name, media_type="application/octet-stream"
            )
        if kind(p) not in ("Photos", "Videos"):
            raise HTTPException(403)
        if (
            preview
            and kind(p) == "Photos"
            and p.suffix.lower() not in (".jpg", ".jpeg", ".png", ".gif", ".webp")
        ):
            try:
                return FileResponse(make_preview(p, lib.db.path.parent / "thumbs"))
            except (OSError, ValueError):
                raise HTTPException(415)
        if thumb:
            try:
                return FileResponse(inspect_media(p, lib.db.path.parent / "thumbs")[0])
            except Exception:
                raise HTTPException(415)
        return FileResponse(
            p, media_type="video/mp4" if p.suffix.lower() == ".m4v" else None
        )
