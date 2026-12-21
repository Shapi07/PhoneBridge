import os

os.environ["QT_QPA_PLATFORM"] = "offscreen"


def test_ui(tmp_path):
    from main import QApplication, Window

    app = QApplication.instance() or QApplication([])
    w = Window(tmp_path, False)
    from PySide6.QtWidgets import QPushButton

    for language, expected in [
        ("English", "Create vault"),
        ("Русский", "Создать сейф"),
        ("Қазақша", "Сейф ашу"),
    ]:
        w.cfg["lang"] = language
        w.style_ui()
        assert w.nav.count() == 14
        for i in range(w.nav.count()):
            w.nav.setCurrentRow(i)
            app.processEvents()
        assert expected in [b.text() for b in w.body.widget().findChildren(QPushButton)]
    w.vault.unlock("temporary test password")
    w.nav.setCurrentRow(0)
    assert not w.vault.deadline
    w.close()
