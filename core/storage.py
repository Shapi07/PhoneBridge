import hashlib
import os
import shutil
import threading
import time
import uuid
from pathlib import Path

import pywintypes
import win32file

from core.security import safe
from core.transfer import digest


def long_path(p):
    if len(str(p)) < 220 or str(p).startswith("\\\\?\\"):
        return p
    if str(p).startswith("\\\\"):
        return Path("\\\\?\\UNC\\" + str(p)[2:])
    return Path("\\\\?\\" + str(p))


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
        self.handles = {}
        self.mutex = threading.RLock()
        self.stamps = {}
        scope = hashlib.sha256(str(self.root).lower().encode()).hexdigest()[:16]
        self.recovery = db.path.parent / "Recovery" / scope / "PhoneBridge Backup"
        self.bin = self.root / ".bin"
        if self.bin.is_symlink() or self.bin.is_junction():
            raise ValueError("Unsafe recycle bin")
        self.bin.mkdir(exist_ok=True)
        for schema in (
            "tags(path,tag,primary key(path,tag))",
            "trash(id primary key,path)",
            "retention(id primary key,removed real)",
            "hashes(path primary key,stamp,hash)",
            "albums(name primary key,cover)",
            "usage(day primary key,size)",
            "backups(date,destination,count)",
        ):
            db.query("create table if not exists " + schema)
        db.query("insert or ignore into retention select id, ? from trash", time.time())

    def release(self, path=None):
        with self.mutex:
            for p in list(self.handles):
                if path is None or p.is_relative_to(path):
                    self.handles.pop(p).Close()

    def hold(self, p):
        with self.mutex:
            if p not in self.handles:
                self.handles[p] = win32file.CreateFile(
                    str(p),
                    win32file.GENERIC_READ,
                    win32file.FILE_SHARE_READ | win32file.FILE_SHARE_WRITE,
                    None,
                    win32file.OPEN_EXISTING,
                    win32file.FILE_FLAG_BACKUP_SEMANTICS,
                    None,
                )

    def protect(self):
        if self.recovery.resolve() != self.recovery or self.recovery.is_relative_to(
            self.root
        ):
            raise ValueError("Unsafe recovery location")
        self.recovery.mkdir(parents=True, exist_ok=True)
        self.hold(self.root)
        self.hold(self.bin)
        for ident, _ in self.bin_rows():
            item = self.bin / ident
            self.hold(item)
            if item.is_dir() and not item.is_junction() and not item.is_symlink():
                for folder, dirs, files in os.walk(item):
                    dirs[:] = [d for d in dirs if not (Path(folder) / d).is_junction()]
                    for name in files:
                        child = Path(folder) / name
                        if not child.is_symlink():
                            self.hold(child)
        failed = []
        for p in self.scan():
            try:
                self.hold(p)
            except pywintypes.error:
                failed.append(p)
        self.backup(self.recovery, automatic=True)
        if failed:
            raise OSError(f"Cannot protect {len(failed)} files: {failed[0]}")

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
        with self.mutex:
            locked = [x for x in self.handles if x.is_relative_to(p)]
            self.release(p)
            try:
                p.rename(q)
            except OSError:
                for x in locked:
                    self.hold(x)
                raise
            for x in locked:
                self.hold(q / x.relative_to(p))
            if self.handles:
                self.hold(q)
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
        if self.path(self.rel(p)) != p or p == self.root:
            raise ValueError("Invalid selection")
        ident = uuid.uuid4().hex
        self.db.query("insert into retention values(?,?)", ident, time.time())
        self.db.query("insert into trash values(?,?)", ident, str(p))
        self.move(p, self.bin / ident)

    def bin_rows(self):
        return [
            (i, p)
            for i, p in self.db.query("select * from trash")
            if len(i) == 32 and i.isalnum() and (self.bin / i).exists()
        ]

    def purge(self):
        expired = dict(
            self.db.query(
                "select * from retention where removed <= ?", time.time() - 30 * 86400
            )
        )
        count = 0
        with self.mutex:
            for i, _ in self.bin_rows():
                if i not in expired:
                    continue
                p = self.bin / i
                if self.bin.resolve() != self.bin or p.is_symlink() or p.is_junction():
                    raise ValueError("Unsafe recycle bin")
                self.release(p)
                if p.is_dir():
                    shutil.rmtree(p)
                else:
                    p.unlink()
                self.db.query("delete from trash where id=?", i)
                self.db.query("delete from retention where id=?", i)
                count += 1
        return count

    def restore(self, i):
        q = self.path(self.rel(Path(dict(self.bin_rows())[i])))
        q.parent.mkdir(parents=True, exist_ok=True)
        self.move(self.bin / i, q)
        self.db.query("delete from trash where id=?", i)
        self.db.query("delete from retention where id=?", i)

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

    def backup(self, dest, restore=False, automatic=False):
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
            q = long_path(q)
            if restore and q.exists():
                continue
            if automatic:
                stamp = (p.stat().st_size, p.stat().st_mtime_ns)
                if q.exists() and self.stamps.get(p) == (stamp, q.stat().st_mtime_ns):
                    continue
                if shutil.disk_usage(self.db.path.parent).free < stamp[0] + 1024**3:
                    raise OSError("Low disk space for PhoneBridge backup")
            if q.exists() and digest(p) == digest(q):
                if automatic:
                    self.stamps[p] = (stamp, q.stat().st_mtime_ns)
                continue
            q.parent.mkdir(exist_ok=True, parents=True)
            tmp = q.with_name(uuid.uuid4().hex + ".part")
            try:
                shutil.copy2(p, tmp)
                if digest(p) != digest(tmp):
                    raise OSError("SHA-256 mismatch")
                if automatic and q.exists():
                    version = long_path(
                        dest.parent / "Versions" / uuid.uuid4().hex / self.rel(p)
                    )
                    version.parent.mkdir(exist_ok=True, parents=True)
                    shutil.copy2(q, version)
                    if digest(version) != digest(q):
                        raise OSError("Backup version verification failed")
                if restore:
                    tmp.rename(q)
                else:
                    tmp.replace(q)
                if automatic:
                    self.stamps[p] = (stamp, q.stat().st_mtime_ns)
                count += 1
            finally:
                tmp.unlink(missing_ok=True)
        if automatic and not count:
            return 0
        self.db.query(
            "insert into backups values(datetime('now','localtime'),?,?)",
            ("Restore " if restore else "Backup ") + str(dest),
            count,
        )
        return count
