import time
from pathlib import Path

from cryptography.exceptions import InvalidTag
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFileDialog, QLineEdit, QListWidget, QListWidgetItem

from translations.labels import tr
from ui.common import box, button, label, row, yes


def vault(w):
    v = w.vault
    if time.monotonic() >= v.deadline:
        v.lock()
        create = not v.config.exists()
        password = QLineEdit()
        password.setEchoMode(QLineEdit.Password)
        password.setPlaceholderText("Password")
        confirm = QLineEdit()
        confirm.setEchoMode(QLineEdit.Password)
        confirm.setPlaceholderText("Repeat password")
        confirm.setVisible(create)
        error = label("", "warning")

        def unlock():
            secret = password.text()
            if create and (secret != confirm.text() or len(secret) < 12):
                error.setText(tr(w, "Use matching passwords of 12+ characters"))
                return
            password.clear()
            confirm.clear()
            try:
                v.unlock(secret)
            except InvalidTag:
                error.setText(tr(w, "Wrong password or damaged vault"))
                return
            w.render()

        password.returnPressed.connect(unlock)
        confirm.returnPressed.connect(unlock)
        return box(
            label("AES-256-GCM   ·   Argon2id", "card"),
            label(
                "Local only. No password recovery. Locks after five minutes or when you leave."
            ),
            password,
            confirm,
            button("Create vault" if create else "Unlock", unlock, True),
            error,
            None,
        )
    listing = QListWidget()
    timer = label()

    def refresh(_=None):
        listing.clear()
        for ident, name in v.entries():
            item = QListWidgetItem(name)
            item.setData(Qt.UserRole, ident)
            listing.addItem(item)

    def lock():
        v.lock()
        w.render()

    def tick():
        seconds = int(v.deadline - time.monotonic())
        if seconds <= 0:
            lock()
        else:
            timer.setText(f"🔒  {seconds // 60}:{seconds % 60:02d}")

    def add():
        paths = QFileDialog.getOpenFileNames(w, "PhoneBridge")[0]
        if paths:
            w.work(lambda: [v.add(Path(p)) for p in paths], refresh)

    def export():
        item = listing.currentItem()
        if not item or not yes(w, "Save an unencrypted copy outside the vault?"):
            return
        ident = item.data(Qt.UserRole)
        out = QFileDialog.getSaveFileName(w, "PhoneBridge", item.text())[0]
        if out:
            dest = Path(out)
            if dest.resolve().is_relative_to(w.lib.root):
                raise ValueError(tr(w, "Choose a folder outside My Storage"))
            w.work(lambda: v.export(ident, dest), lambda _: w.status.setText("✓"))

    def remove():
        item = listing.currentItem()
        if item and yes(w, "Permanently delete the encrypted copy?"):
            v.key()
            (v.root / item.data(Qt.UserRole)).unlink()
            refresh()

    w.tick = tick
    refresh()
    return box(
        row(timer, button("Lock", lock)),
        label(
            "Import creates an encrypted copy. The original stays in its current location.",
            "warning",
        ),
        listing,
        row(
            button("Import files", add, True),
            button("Export", export),
            button("Delete", remove),
        ),
    )
