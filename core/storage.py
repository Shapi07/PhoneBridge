import os
import shutil
import uuid
from pathlib import Path

from core.security import safe
from core.transfer import digest


def kind(p: Path) -> str:
    if p.is_dir():
        return "Folders"
    ext = p.suffix.lower()[1:]
    for label, types in {
        "Photos": "jpg jpeg png heic heif webp gif bmp tif tiff",
        "Videos": "mp4 mov mkv webm avi m4v 3gp mpg mpeg wmv",
        "Music": "mp3 wav aac flac ogg m4a",
        "Archives": "zip rar 7z gz tar",
    }.items():
        if ext in types.split():
            return label
    return "Documents"


class Library:
    def __init__(self, root: Path, db):
        if root.is_symlink() or root.is_junction() or root == Path(root.anchor):
            raise ValueError("Select a dedicated local storage folder")
        root.mkdir(parents=True, exist_ok=True)
        self.root = root.resolve()
        self.db = db
        self.bin = self.root / ".bin"
        if self.bin.is_symlink() or self.bin.is_junction():
            raise ValueError("Unsafe recycle bin")
        self.bin.mkdir(exist_ok=True)
        for schema in (
            "tags(path,tag,primary key(path,tag))",
            "trash(id primary key,path)",
            "hashes(path primary key,stamp,hash)",
            "albums(name primary key,cover)",
            "usage(day primary key,size)",
            "backups(date,destination,count)",
        ):
            db.query("create table if not exists " + schema)

    def path(self, rel: str) -> Path:
        p = self.root
        if p.is_symlink() or p.is_junction() or p.resolve() != p:
            raise ValueError("Storage location changed")
        if rel == "":
            return p
        for name in rel.split("/"):
            if name.startswith(".") or name.lower().endswith(".part") or "~" in name:
                raise ValueError("Hidden or reserved name")
            p = p / safe(name)
            if (
                p.is_symlink()
                or p.is_junction()
                or not p.resolve().is_relative_to(self.root)
                or (p.is_file() and p.stat().st_nlink > 1)
            ):
                raise ValueError("Link refused")
        return p

    def rel(self, p):
        return "" if p == self.root else p.relative_to(self.root).as_posix()

    def scan(self, folder=None, recursive=True):
        for p in (folder or self.root).iterdir():
            try:
                self.path(self.rel(p))
                if recursive and p.is_dir():
                    yield from self.scan(p)
                else:
                    yield p
            except (ValueError, OSError):
                continue

    def tag(self, p, label):
        self.db.query("insert or ignore into tags values(?,?)", str(p), label)

    def tags(self, p):
        return [
            r[0] for r in self.db.query("select tag from tags where path=?", str(p))
        ]

    def move(self, p, q):
        if q.exists():
            raise FileExistsError(q.name)
        p.rename(q)
        for table, col in (("tags", "path"), ("albums", "cover")):
            self.db.query(
                f"update or replace {table} set {col}=?||substr({col},?) where {col}=? or instr({col},?)=1",
                str(q),
                len(str(p)) + 1,
                str(p),
                str(p) + os.sep,
            )
        return q

    def trash(self, p):
        ident = uuid.uuid4().hex
        self.db.query("insert into trash values(?,?)", ident, str(p))
        self.move(p, self.bin / ident)

    def bin_rows(self):
        return [
            (i, p)
            for i, p in self.db.query("select * from trash")
            if (self.bin / i).exists()
        ]

    def restore(self, i):
        q = self.path(self.rel(Path(dict(self.bin_rows())[i])))
        q.parent.mkdir(parents=True, exist_ok=True)
        self.move(self.bin / i, q)
        self.db.query("delete from trash where id=?", i)

    def duplicates(self):
        sizes = {}
        groups = {}
        for p in self.scan():
            sizes.setdefault(p.stat().st_size, []).append(p)
        for size, items in sizes.items():
            if len(items) < 2:
                continue
            for p in items:
                stamp = f"{size}/{p.stat().st_mtime_ns}"
                row = self.db.query(
                    "select hash from hashes where path=? and stamp=?", str(p), stamp
                )
                h = row[0][0] if row else digest(p)
                if not row:
                    self.db.query("replace into hashes values(?,?,?)", str(p), stamp, h)
                groups.setdefault(h, []).append(p)
        return [g for g in groups.values() if len(g) > 1]

    def backup(self, dest, restore=False):
        dest = dest.resolve()
        if dest.is_relative_to(self.root) or self.root.is_relative_to(dest):
            raise ValueError("Choose a separate folder")
        count = 0
        for p in dest.rglob("*") if restore else self.scan():
            if not p.is_file():
                continue
            q = (
                self.path(p.relative_to(dest).as_posix())
                if restore
                else dest / self.rel(p)
            )
            if not q.resolve().is_relative_to(self.root if restore else dest):
                raise ValueError("Link refused")
            if q.exists() and (restore or digest(p) == digest(q)):
                continue
            q.parent.mkdir(exist_ok=True, parents=True)
            tmp = q.with_name(uuid.uuid4().hex + ".part")
            try:
                shutil.copy2(p, tmp)
                if digest(p) != digest(tmp):
                    raise IOError("SHA-256 mismatch")
                if restore:
                    tmp.rename(q)
                else:
                    tmp.replace(q)
                count += 1
            finally:
                tmp.unlink(missing_ok=True)
        self.db.query(
            "insert into backups values(datetime('now','localtime'),?,?)",
            ("Restore " if restore else "Backup ") + str(dest),
            count,
        )
        return count
