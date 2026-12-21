import socket
import time

import qrcode
from PIL.ImageQt import ImageQt
from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QListWidget, QPlainTextEdit

from translations.labels import tr
from ui.common import ask, box, button, label, row, size, yes


def dashboard(w):
    b = w.b
    qr = label()
    qr.setAlignment(Qt.AlignCenter)
    qr.setFixedSize(285, 285)
    link = label("", "card")
    stats = label("", "card")
    recent = label("", "card")
    speed = label()
    last = ""

    def tick():
        nonlocal last
        if not b:
            link.setText(tr(w, w.error or "Offline"))
            return
        if last != b.token:
            im = (
                qrcode.make(b.origin + "#" + b.token, box_size=6)
                .get_image()
                .convert("RGBA")
            )
            qr.setPixmap(
                QPixmap.fromImage(ImageQt(im)).scaled(
                    im.width, im.height, Qt.KeepAspectRatio, Qt.FastTransformation
                )
            )
            last = b.token
        link.setText(
            socket.gethostname()
            + "   ·   "
            + tr(w, "● Online" if w.server.started else "Starting")
            + "\n"
            + b.origin
            + "    PIN   "
            + b.code
        )
        count, total = w.db.query(
            "select count(*),coalesce(sum(size),0) from history where status='OK'"
        )[0]
        stats.setText(
            f"{sum(bool(b.valid(k)) and time.monotonic() - d.get('seen', 0) < 6 for k, d in b.devices.copy().items())} {tr(w, 'devices')}       {count} {tr(w, 'files')}       {size(total)}"
        )
        speed.setText("\n".join(j.progress() for j in b.active) or "0 MB/s")
        recent.setText(
            "\n".join(
                f"{d}   {name}    {size(n)}    {s}"
                for d, name, n, s in w.db.query(
                    "select direction,name,size,status from history order by rowid desc limit 4"
                )
            )
            or tr(w, "No transfers yet")
        )

    w.tick = tick
    tick()
    return box(
        label(
            "HTTPS · TLS"
            if w.cfg.get("tls")
            else "HTTP is unencrypted. Use trusted Wi-Fi only.",
            "card" if w.cfg.get("tls") else "warning",
        ),
        row(
            qr,
            box(
                link,
                stats,
                speed,
                row(
                    button("Stop Connection", w.stop)
                    if b
                    else button("Start Connection", w.start, True),
                    button("Devices", lambda: w.nav.setCurrentRow(9)),
                ),
            ),
        ),
        label("＋    Drop files here to share with all approved devices", "drop"),
        button("Select files", w.pick, True),
        label("Recent transfers", "muted"),
        recent,
        None,
    )


def send(w):
    b = w.b
    if not b:
        return button("Start Connection", w.start, True)
    files = QListWidget()
    tasks = QListWidget()
    messages = QPlainTextEdit()
    messages.setReadOnly(True)
    field = QPlainTextEdit()
    field.setPlaceholderText("Text or link")
    field.setMaximumHeight(76)
    keys = []
    jobs = []

    def tick():
        if keys != list(b.files):
            keys[:] = list(b.files)
            files.clear()
            files.addItems([str(b.files[k]) for k in keys])
        jobs[:] = b.active
        n = tasks.currentRow()
        tasks.clear()
        tasks.addItems([j.progress() for j in jobs])
        tasks.setCurrentRow(n)
        text = "\n\n".join(b.messages)
        if messages.toPlainText() != text:
            messages.setPlainText(text)

    def post():
        if field.toPlainText():
            b.messages.append("PC · " + field.toPlainText()[:16000])
            b.messages = b.messages[-50:]
            field.clear()

    def cancel():
        if tasks.currentRow() >= 0:
            jobs[tasks.currentRow()].cancel = True

    def remove():
        if files.currentRow() >= 0:
            b.files.pop(keys[files.currentRow()], None)

    w.tick = tick
    tick()
    return box(
        label("Shared with all approved devices", "warning"),
        files,
        row(button("+ Files", w.pick, True), button("Unshare", remove)),
        tasks,
        button("Cancel selected transfer", cancel),
        messages,
        field,
        row(
            button("Send text", post, True),
            button("Clear text", lambda: b.messages.clear()),
        ),
    )


def devices(w):
    b = w.b
    if not b:
        return button("Start Connection", w.start, True)
    items = QListWidget()
    keys = []

    def tick():
        old = keys[items.currentRow()] if items.currentRow() >= 0 else ""
        keys[:] = list(b.devices)
        items.clear()
        for k in keys:
            d = b.devices.get(k)
            if not d:
                continue
            status = (
                ("Storage" if d.get("storage") else "Connected")
                if b.valid(k)
                else "Pending"
            )
            if d["allowed"] and time.monotonic() - d.get("seen", 0) > 6:
                status = "Offline"
            items.addItem(
                f"{tr(w, status)}   ·   {d['name']} ({d['kind']})   ·   {d['ip']}   ·   {d['time']}   ·   {d['count']} {tr(w, 'files')}   {size(d['bytes'])}"
            )
        if old in keys:
            items.setCurrentRow(keys.index(old))

    def action(a):
        if items.currentRow() < 0:
            return
        k = keys[items.currentRow()]
        d = b.devices[k]
        if a.startswith("Allow"):
            if a == "Allow storage" and not yes(
                w,
                "Allow browsing, downloading and adding files throughout My Storage?",
            ):
                return

            d.update(
                allowed=True,
                storage=a == "Allow storage",
                expires=time.monotonic() + 3600,
            )
            b.rotate()
        elif a == "Rename":
            d["name"] = ask(w, "Device name", d["name"]) or d["name"]
        else:
            if a == "Block":
                b.blocked.add(d["ip"])
            b.devices.pop(k, None)
        tick()

    w.tick = tick
    tick()
    return box(
        label(
            "Allow grants access to shared files, text and uploads. Allow storage also opens the whole library.",
            "warning",
        ),
        items,
        row(
            *(
                button(a, lambda a=a: action(a), a == "Allow")
                for a in (
                    "Allow",
                    "Allow storage",
                    "Reject",
                    "Disconnect",
                    "Block",
                    "Rename",
                )
            )
        ),
    )
