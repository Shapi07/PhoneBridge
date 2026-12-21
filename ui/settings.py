import subprocess
import sys
import winreg
from pathlib import Path

from PySide6.QtWidgets import QCheckBox, QFileDialog, QLineEdit, QSpinBox

from core.network import interfaces, mobile
from core.storage import Library
from translations.labels import tr
from ui.common import box, button, combo, label, row, yes


def settings(w):
    cfg = w.cfg
    lang = combo(["English", "Русский", "Қазақша"], cfg.get("lang", "English"))
    light = combo([tr(w, "Dark"), tr(w, "Light")], tr(w, cfg.get("theme", "Dark")))
    ip = combo([])
    for address in interfaces():
        ip.addItem(("Tailscale · 4G/5G · " if mobile(address) else "") + address, address)
    ip.setCurrentIndex(ip.findData(w.ip))
    port = QSpinBox()
    port.setRange(1024, 65535)
    port.setValue(cfg.get("port", 8765))
    pin = QLineEdit()
    pin.setPlaceholderText("Random PIN · 5 minutes")
    pin.setEchoMode(QLineEdit.Password)
    pin.setText(cfg.get("pin", ""))
    path = label(str(w.lib.root), "card")

    def choose():
        dest = QFileDialog.getExistingDirectory(w, tr(w, "Choose parent directory"))
        if dest:
            path.setText(str(Path(dest) / "PhoneBridge Storage"))

    tls = QCheckBox("HTTPS")
    tls.setChecked(cfg.get("tls", True))

    def network_changed():
        vpn = mobile(ip.currentData())
        if vpn:
            tls.setChecked(True)
        tls.setEnabled(not vpn)

    ip.currentIndexChanged.connect(network_changed)
    network_changed()

    def export_ca():
        import hashlib

        from PySide6.QtWidgets import QMessageBox

        from core.tls import identity

        if not ip.currentData():
            raise ValueError("Select an available network")
        _, _, ca = identity(w.db.path.parent, ip.currentData())
        out = QFileDialog.getSaveFileName(
            w, "Export certificate", "PhoneBridge.cer", "Certificate (*.cer)"
        )[0]
        if out:
            with Path(out).open("xb") as f:
                f.write(ca.read_bytes())
            QMessageBox.information(
                w, "SHA-256", hashlib.sha256(ca.read_bytes()).hexdigest()
            )

    checks = {}
    for name in ("Windows startup", "Minimize to tray", "Notifications", "Sound"):
        checks[name] = QCheckBox(name)
        checks[name].setChecked(cfg.get(name, name == "Notifications"))

    def save(reset=False):
        if not reset and ip.currentData() not in interfaces():
            raise ValueError("Select an available network")
        if (
            not reset
            and pin.text()
            and (
                not pin.text().isascii()
                or not pin.text().isdigit()
                or len(pin.text()) != 6
            )
        ):
            raise ValueError(tr(w, "Use six digits"))
        if (
            not reset
            and not tls.isChecked()
            and not yes(
                w,
                "HTTP is unencrypted and disables automatic login on Wi-Fi. Continue?",
            )
        ):
            return
        new = (
            {}
            if reset
            else dict(
                tls=tls.isChecked(),
                lang=lang.currentText(),
                theme=["Dark", "Light"][light.currentIndex()],
                ip=ip.currentData(),
                port=port.value(),
                pin=pin.text(),
                root=path.text(),
                **{k: c.isChecked() for k, c in checks.items()},
            )
        )
        lib = Library(Path(new.get("root", w.default)), w.db)
        if new.get("Windows startup", False) != cfg.get("Windows startup", False):
            with winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                r"Software\Microsoft\Windows\CurrentVersion\Run",
                0,
                winreg.KEY_SET_VALUE,
            ) as reg:
                if new.get("Windows startup"):
                    exe = (
                        [sys.executable]
                        if getattr(sys, "frozen", False)
                        else [
                            str(Path(sys.executable).with_name("pythonw.exe")),
                            str(Path(sys.argv[0]).resolve()),
                        ]
                    )
                    winreg.SetValueEx(
                        reg,
                        "PhoneBridge",
                        0,
                        winreg.REG_SZ,
                        subprocess.list2cmdline(exe),
                    )
                else:
                    try:
                        winreg.DeleteValue(reg, "PhoneBridge")
                    except FileNotFoundError:
                        pass
        w.stop()
        w.db.save(new)
        w.cfg = new
        old = w.lib
        if w.guard_job and not w.guard_job.done():
            w.guard_job.add_done_callback(lambda _: old.release())
        else:
            old.release()
        w.lib = lib
        if w.guard_timer.isActive():
            w.protect_storage()
        w.ip = new.get("ip", next(iter(interfaces())))
        w.style_ui()
        w.nav.setCurrentRow(0)
        w.start()

    return box(
        row(lang, light),
        label("Storage · switching folders leaves existing files in place", "muted"),
        path,
        button("Choose disk / folder", choose),
        row(tls, button("Export certificate", export_ca)),
        row(label("Network"), ip, label("Port"), port),
        label("4G/5G · Connect both devices to Tailscale, then select Tailscale above.", "muted"),
        row(label("Optional PIN · stored locally"), pin),
        *checks.values(),
        label(
            "HTTP is unencrypted. Allow PhoneBridge only on a trusted private network. If unreachable check Wi-Fi isolation and Windows Firewall.",
            "warning",
        ),
        row(
            button("Apply and restart server", save, True),
            button(
                "Reset settings",
                lambda: save(True) if yes(w, "Reset settings?") else None,
            ),
        ),
        None,
    )
