import subprocess
import sys
import winreg
from pathlib import Path

from PySide6.QtWidgets import QCheckBox, QFileDialog, QLineEdit, QSpinBox

from core.network import interfaces
from core.storage import Library
from ui.common import box, button, combo, label, row, yes


def settings(w):
    cfg = w.cfg
    lang = combo(["English", "Русский", "Қазақша"], cfg.get("lang", "English"))
    light = combo(["Dark", "Light"], cfg.get("theme", "Dark"))
    ip = combo(list(interfaces()), w.ip)
    port = QSpinBox()
    port.setRange(1024, 65535)
    port.setValue(cfg.get("port", 8765))
    pin = QLineEdit()
    pin.setPlaceholderText("Random PIN · 5 minutes")
    pin.setEchoMode(QLineEdit.Password)
    pin.setText(cfg.get("pin", ""))
    path = label(str(w.lib.root), "card")

    def choose():
        dest = QFileDialog.getExistingDirectory(w, "Choose parent directory")
        if dest:
            path.setText(str(Path(dest) / "PhoneBridge Storage"))

    checks = {}
    for name in ("Windows startup", "Minimize to tray", "Notifications", "Sound"):
        checks[name] = QCheckBox(name)
        checks[name].setChecked(cfg.get(name, name == "Notifications"))

    def save(reset=False):
        if (
            not reset
            and pin.text()
            and (
                not pin.text().isascii()
                or not pin.text().isdigit()
                or len(pin.text()) != 6
            )
        ):
            raise ValueError("Use six digits")
        new = (
            {}
            if reset
            else dict(
                lang=lang.currentText(),
                theme=light.currentText(),
                ip=ip.currentText(),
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
        w.lib = lib
        w.ip = new.get("ip", next(iter(interfaces())))
        w.style_ui()
        w.nav.setCurrentRow(0)
        w.start()

    return box(
        row(lang, light),
        label("Storage · switching folders leaves existing files in place", "muted"),
        path,
        button("Choose disk / folder", choose),
        row(label("Network"), ip, label("Port"), port),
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
