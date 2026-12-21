import os
import secrets
import shutil
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import uvicorn
from PySide6.QtCore import QPropertyAnimation, QTimer, QUrl, Signal
from PySide6.QtGui import QDesktopServices, QIcon
from PySide6.QtWidgets import (
    QApplication,
    QFileDialog,
    QGraphicsOpacityEffect,
    QListWidget,
    QMainWindow,
    QMessageBox,
    QScrollArea,
    QSystemTrayIcon,
)

from core.network import interfaces, mobile
from core.server import WEB, Bridge
from core.storage import Library
from core.tls import identity
from core.vault import Vault
from database.db_manager import Store
from translations.labels import tr
from ui.common import box, label, row, theme
from ui.dashboard import dashboard, devices, send
from ui.history import analytics, history, trash
from ui.library import library
from ui.settings import settings
from ui.vault import vault

names = [
    "Dashboard",
    "Send & Receive",
    "My Storage",
    "Photos",
    "Videos",
    "Albums",
    "Documents",
    "Favorites",
    "Storage Analytics",
    "Devices",
    "Transfer History",
    "Recycle Bin",
    "Settings",
    "Private Vault",
]
languages = {
    "English": names,
    "Русский": "Главная|Обмен|Хранилище|Фото|Видео|Альбомы|Документы|Избранное|Статистика|Устройства|История|Корзина|Настройки|Сейф".split(
        "|"
    ),
    "Қазақша": "Басты бет|Алмасу|Қойма|Фотолар|Бейнелер|Альбомдар|Құжаттар|Таңдаулылар|Статистика|Құрылғылар|Тарих|Себет|Баптаулар|Сейф".split(
        "|"
    ),
}


class Window(QMainWindow):
    completed = Signal(object, object, int)

    def __init__(self, data: Path, auto=True):
        super().__init__()
        self.setWindowTitle("PhoneBridge 1.2.1")
        self.setWindowIcon(QIcon(str(WEB / "logo.svg")))
        self.resize(1190, 820)
        self.setMinimumSize(860, 640)
        self.setAcceptDrops(True)
        data.mkdir(exist_ok=True, parents=True)
        self.db = Store(data / "bridge.sqlite")
        self.cfg = self.db.settings()
        self.default = (
            Path.home() / "Downloads" if auto else data
        ) / "PhoneBridge Storage"
        self.cache = data / "thumbs"
        try:
            self.lib = Library(Path(self.cfg.get("root", self.default)), self.db)
        except (OSError, ValueError):
            self.lib = Library(data / "Offline", self.db)
            auto = False
            self.cfg["unavailable"] = True
        self.ip = self.cfg.get("ip", next(iter(interfaces())))
        self.pool = ThreadPoolExecutor(3)
        self.completed.connect(self.done)
        self.b = None
        self.tick = None
        self.error = (
            "Storage unavailable. Select a folder in Settings."
            if self.cfg.get("unavailable")
            else ""
        )
        self.album = ""
        self.gen = 0
        self.vault = Vault(data / ".private")
        self.nav = QListWidget()
        self.nav.setFixedWidth(212)
        self.head = label("", "title")
        self.status = label("", "warning")
        self.body = QScrollArea()
        self.body.setWidgetResizable(True)
        self.body.setFrameShape(QScrollArea.NoFrame)
        brand = label()
        brand.setPixmap(self.windowIcon().pixmap(34, 34))
        brand.setFixedSize(36, 36)
        self.slogan = label("", "muted")
        self.setCentralWidget(
            row(
                box(
                    row(brand, label("PhoneBridge", "title")),
                    self.nav,
                    label("  v1.2.1", "muted"),
                ),
                box(
                    self.head,
                    self.status,
                    self.body,
                    self.slogan,
                ),
            )
        )
        self.centralWidget().layout().setStretch(1, 1)
        self.style_ui()
        self.tray = QSystemTrayIcon(self.windowIcon(), self)
        self.tray.activated.connect(lambda *_: self.showNormal())
        self.tray.messageClicked.connect(lambda: self.nav.setCurrentRow(9))
        if auto:
            self.tray.show()
        self.nav.currentRowChanged.connect(self.render)
        self.nav.setCurrentRow(0)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_state)
        self.timer.start(850)
        self.previous = None
        self.pending = 0
        self.guard_job = None
        self.guard_error = ""
        self.guard_timer = QTimer(self)
        self.guard_timer.timeout.connect(self.protect_storage)
        if auto:
            self.guard_timer.start(15000)
            self.protect_storage()
            self.start()

    def protect_storage(self):
        if (
            not self.b
            and mobile(self.ip)
            and self.error.startswith("Network")
            and self.ip in interfaces()
        ):
            self.start()
        if self.guard_job:
            if not self.guard_job.done():
                return
            error = self.guard_job.exception()
            if error and self.guard_error != str(error):
                self.tray.showMessage("PhoneBridge · Backup", str(error))
            self.guard_error = str(error) if error else ""
        if not self.cfg.get("unavailable"):
            self.guard_job = self.pool.submit(self.lib.protect)

    def style_ui(self):
        self.setStyleSheet(theme(self.cfg.get("theme") == "Light"))
        self.slogan.setText(tr(self, "Your Files. Your Devices. Your Storage."))
        self.nav.blockSignals(True)
        self.nav.clear()
        self.nav.addItems(
            [
                f"{icon}   {name}"
                for icon, name in zip(
                    "⌂ ⇄ ▤ ▧ ▷ ◫ ▥ ★ ◔ ◉ ↻ ♲ ⚙ ◈".split(),
                    languages[self.cfg.get("lang", "English")],
                )
            ]
        )
        self.nav.blockSignals(False)

    def render(self, *_):
        self.gen += 1
        self.tick = None
        i = self.nav.currentRow()
        if i < 0:
            return
        if i != 13:
            self.vault.lock()
        self.head.setText(self.nav.currentItem().text())
        fn = {
            0: dashboard,
            1: send,
            8: analytics,
            9: devices,
            10: history,
            11: trash,
            12: settings,
            13: vault,
        }.get(i)
        page = fn(self) if fn else library(self, names[i])
        from translations.labels import apply

        apply(page, self.cfg.get("lang", "English"))
        self.body.setWidget(page)
        effect = QGraphicsOpacityEffect(page)
        page.setGraphicsEffect(effect)
        self.fade = QPropertyAnimation(effect, b"opacity", self)
        self.fade.setDuration(160)
        self.fade.setStartValue(0.45)
        self.fade.setEndValue(1.0)
        self.fade.finished.connect(lambda: page.setGraphicsEffect(None))
        self.fade.start(QPropertyAnimation.DeleteWhenStopped)

    def work(self, fn, callback):
        gen = self.gen
        self.pool.submit(fn).add_done_callback(
            lambda f: (
                self.completed.emit(f, callback, gen) if not f.cancelled() else None
            )
        )

    def done(self, f, callback, gen):
        if f.exception():
            self.status.setText(str(f.exception()))
        elif gen == self.gen:
            callback(f.result())

    def start(self):
        if self.b or self.cfg.get("unavailable"):
            return
        self.error = (
            "Storage unavailable. Select a folder in Settings."
            if self.cfg.get("unavailable")
            else ""
        )
        if self.ip not in interfaces():
            self.error = "Network unavailable · Settings"
            self.render()
            return
        port = self.cfg.get("port", 8765)
        tls = mobile(self.ip) or self.cfg.get("tls", True)
        options = {}
        if tls:
            cert, key, _ = identity(self.db.path.parent, self.ip)
            options = dict(ssl_certfile=str(cert), ssl_keyfile=str(key))
        b = self.b = Bridge(
            self.lib.root,
            f"{self.ip}:{port}",
            self.db,
            self.cfg.get("pin", ""),
            tls=tls,
        )
        server = self.server = uvicorn.Server(
            uvicorn.Config(
                b.app,
                host=self.ip,
                port=port,
                **options,
                access_log=False,
                log_config=None,
                proxy_headers=False,
                limit_concurrency=32,
                ws_max_size=1024,
                ws="websockets-sansio",
                timeout_graceful_shutdown=3,
            )
        )
        self.thread = threading.Thread(target=server.run, daemon=True)
        self.thread.start()
        self.render()

    def stop(self):
        if self.b:
            self.b.devices.clear()
            self.server.should_exit = True
            self.thread.join(4)
            self.b = None
        self.render()

    def update_state(self):
        b = self.b
        if b:
            if not self.thread.is_alive() or self.ip not in interfaces():
                self.error = (
                    "Network or port unavailable · Check Settings and Windows Firewall"
                )
                self.stop()
                return
            now = time.monotonic()
            if b.until < now:
                b.rotate()
            for k, d in b.devices.copy().items():
                if d["expires"] < now:
                    b.devices.pop(k, None)
            n = sum(not d["allowed"] for d in b.devices.copy().values())
            if n > self.pending and self.cfg.get("Notifications", True):
                self.tray.showMessage(
                    "PhoneBridge", tr(self, "Connection request · Devices")
                )
            self.pending = n
            if n:
                self.status.setText(
                    f"{tr(self, 'Devices')}   ·   {n}   {tr(self, 'Pending')}"
                )
            elif self.status.text().startswith(tr(self, "Devices")):
                self.status.clear()
            latest = self.db.query(
                "select rowid,name,status from history order by rowid desc limit 1"
            )
            if latest and self.previous is not None and latest != self.previous:
                _, name, status = latest[0]
                if self.cfg.get("Notifications", True):
                    self.tray.showMessage(status, name)
                if self.cfg.get("Sound"):
                    QApplication.beep()
            self.previous = latest
        if self.tick:
            self.tick()

    def location(self, p):
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(p.parent)))

    def share(self, paths):
        if not self.b:
            raise ValueError("Start Connection first")
        for p in paths:
            if p.is_file() and not p.is_symlink():
                self.b.files[secrets.token_hex(16)] = p
        self.nav.setCurrentRow(1)

    def pick(self, folder=None, refresh=None):
        paths = [Path(s) for s in QFileDialog.getOpenFileNames(self, "PhoneBridge")[0]]
        if folder:
            self.import_files(paths, folder, refresh)
        elif paths:
            self.share(paths)

    def import_files(self, paths, folder, refresh):
        lib = self.lib

        def copy():
            for p in paths:
                q = lib.path(lib.rel(folder / p.name))
                if p.resolve() == q.resolve():
                    continue
                with p.open("rb") as src, q.open("xb") as dst:
                    shutil.copyfileobj(src, dst)

        self.work(copy, lambda _: refresh())

    def dragEnterEvent(self, e):
        if e.mimeData().hasUrls():
            e.acceptProposedAction()

    def dropEvent(self, e):
        paths = [Path(u.toLocalFile()) for u in e.mimeData().urls() if u.isLocalFile()]
        if self.nav.currentRow() == 13:
            return
        if self.nav.currentRow() == 2:
            self.import_files(paths, self.lib.root, self.render)
        else:
            self.share(paths)

    def changeEvent(self, e):
        super().changeEvent(e)
        if self.isMinimized() and getattr(self, "cfg", {}).get("Minimize to tray"):
            self.hide()

    def closeEvent(self, e):
        self.guard_timer.stop()
        self.vault.lock()
        self.timer.stop()
        self.tick = None
        if self.b:
            self.b.devices.clear()
            self.server.should_exit = True
            self.thread.join(5)
        self.pool.shutdown(wait=True, cancel_futures=True)
        self.lib.release()
        self.tray.hide()
        e.accept()


if __name__ == "__main__":
    smoke = "--smoke" in sys.argv
    if smoke:
        os.environ["QT_QPA_PLATFORM"] = "offscreen"
    app = QApplication(sys.argv)
    sys.excepthook = lambda t, v, tb: (
        QMessageBox.warning(None, "PhoneBridge", str(v))
        if not smoke
        else sys.__excepthook__(t, v, tb)
    )
    tmp = tempfile.TemporaryDirectory() if smoke else None
    w = Window(
        Path(tmp.name) if smoke else Path(os.environ["LOCALAPPDATA"]) / "PhoneBridge",
        not smoke,
    )
    w.show()
    if smoke:
        import socket

        with socket.socket() as probe:
            probe.bind(("127.0.0.1", 0))
            w.cfg["port"] = probe.getsockname()[1]
        w.ip = "127.0.0.1"
        w.cfg["tls"] = True
        w.start()

        def verify():
            import urllib.request

            try:
                import ssl

                ca = identity(w.db.path.parent, w.ip)[2]
                ctx = ssl.create_default_context(cadata=ca.read_bytes())
                w.db.save({"pin": "397156"})
                assert w.db.settings()["pin"] == "397156"
                w.vault.unlock("ephemeral smoke test")
                item = w.vault.add(WEB / "index.html")
                w.vault.export(item, Path(tmp.name) / "export.html")
                assert (Path(tmp.name) / "export.html").read_bytes() == (
                    WEB / "index.html"
                ).read_bytes()
                w.vault.lock()
                assert (
                    urllib.request.build_opener(
                        urllib.request.ProxyHandler({}),
                        urllib.request.HTTPSHandler(context=ctx),
                    )
                    .open(w.b.origin, timeout=3)
                    .status
                    == 200
                )
                for i in range(w.nav.count()):
                    w.nav.setCurrentRow(i)
                w.close()
                app.exit(0)
            except Exception:
                app.exit(1)

        QTimer.singleShot(2200, verify)
    sys.exit(app.exec())
