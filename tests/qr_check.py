import os
import sys
import tempfile
from pathlib import Path

os.environ["QT_QPA_PLATFORM"] = "offscreen"
sys.path.insert(0, str(Path(".tools/qr-test").resolve()))
import zxingcpp
from PIL.ImageQt import fromqpixmap
from PySide6.QtGui import QFontDatabase
from PySide6.QtTest import QTest

from main import QApplication, Window

app = QApplication([])
for name in ("segoeui", "segoeuib", "seguisym"):
    QFontDatabase.addApplicationFont(f"C:/Windows/Fonts/{name}.ttf")
with tempfile.TemporaryDirectory() as temp:
    w = Window(Path(temp), False)
    w.ip = "127.0.0.1"
    w.start()
    w.show()
    try:
        for lang, theme in [
            ("English", "Dark"),
            ("Русский", "Light"),
            ("Қазақша", "Dark"),
        ]:
            w.cfg.update(lang=lang, theme=theme)
            w.style_ui()
            w.nav.setCurrentRow(0)
            QTest.qWait(450)
            code = zxingcpp.read_barcode(fromqpixmap(w.grab()).convert("RGB"))
            assert code and code.text == w.b.origin + "#" + w.b.token
            print("QR OK", theme)
    finally:
        w.close()
