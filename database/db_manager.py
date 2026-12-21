import base64
import json
import sqlite3
import time
from contextlib import closing

import pywintypes
import win32crypt


class Store:
    def __init__(self, path):
        self.path = path
        self.query(
            "create table if not exists history(date,name,size,type,direction,device,seconds,status,path,sha256)"
        )
        self.query("create table if not exists prefs(id primary key,value)")

        self.query("""CREATE TABLE IF NOT EXISTS saved_devices(
            id TEXT PRIMARY KEY, name TEXT NOT NULL, kind TEXT NOT NULL,
            ip TEXT NOT NULL, last_connected TEXT NOT NULL,
            files INTEGER DEFAULT 0, bytes INTEGER DEFAULT 0)""")

        if "storage" not in {
            row[1] for row in self.query("PRAGMA table_info(saved_devices)")
        }:
            self.query(
                "ALTER TABLE saved_devices ADD COLUMN storage INTEGER NOT NULL DEFAULT 0"
            )

        columns = {row[1] for row in self.query("PRAGMA table_info(saved_devices)")}
        if "trusted_until" not in columns:
            self.query(
                "ALTER TABLE saved_devices ADD COLUMN trusted_until INTEGER NOT NULL DEFAULT 0"
            )
        if "scope" not in columns:
            self.query(
                "ALTER TABLE saved_devices ADD COLUMN scope TEXT NOT NULL DEFAULT ''"
            )

    def autologin(self, ident, folder):
        rows = self.query(
            "SELECT name,storage FROM saved_devices WHERE id=? AND scope=? AND trusted_until>?",
            ident,
            str(folder.resolve()),
            int(time.time()),
        )
        return rows[0] if rows else None

    def saved_devices(self):
        return self.query(
            "SELECT id,name,kind,ip,last_connected,CASE WHEN trusted_until>? THEN storage END,files,bytes FROM saved_devices ORDER BY last_connected DESC, name",
            int(time.time()),
        )

    def remember(self, device, storage=False, folder=None):
        self.query(
            """INSERT INTO saved_devices(id,name,kind,ip,last_connected,storage,scope,trusted_until)
            VALUES(?,?,?,?,datetime('now','localtime'),?,?,?)
            ON CONFLICT(id) DO UPDATE SET kind=excluded.kind,ip=excluded.ip,
            last_connected=excluded.last_connected,storage=excluded.storage,scope=excluded.scope,trusted_until=excluded.trusted_until""",
            device["device_id"],
            device["name"],
            device["kind"],
            device["ip"],
            int(storage),
            str(folder.resolve()) if folder else "",
            int(time.time()) + 30 * 86400 if folder else 0,
        )

    def rename_device(self, ident, name):
        self.query("UPDATE saved_devices SET name=? WHERE id=?", name, ident)

    def forget_device(self, ident):
        self.query("DELETE FROM saved_devices WHERE id=?", ident)

    def query(self, sql, *args):
        with closing(sqlite3.connect(self.path)) as db, db:
            return db.execute(sql, args).fetchall()

    def settings(self):
        data = json.loads(dict(self.query("select * from prefs")).get(1, "{}"))
        legacy = data.pop("security_version", 0) < 1
        protected = data.pop("protected_pin", None)
        if protected:
            try:
                data["pin"] = win32crypt.CryptUnprotectData(
                    base64.b64decode(protected), None, None, None, 1
                )[1].decode("ascii")
            except (pywintypes.error, ValueError):
                # Never fall back to an unprotected stored PIN.
                data.pop("pin", None)
        if legacy:
            data["tls"] = True
            self.save(data)
        data.setdefault("tls", True)
        return data

    def save(self, obj):
        data = dict(obj, security_version=1)
        pin = data.pop("pin", "")
        if pin:
            sealed = win32crypt.CryptProtectData(
                pin.encode("ascii"), "PhoneBridge PIN", None, None, None, 1
            )
            data["protected_pin"] = base64.b64encode(sealed).decode("ascii")
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("PRAGMA secure_delete=ON")
            db.execute("replace into prefs values(1,?)", (json.dumps(data),))
