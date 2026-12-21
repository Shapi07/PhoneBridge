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


def test_offline_saved_devices(tmp_path, monkeypatch):
    from main import QApplication, Window
    from PySide6.QtWidgets import QListWidget, QPushButton

    app = QApplication.instance() or QApplication([])
    w = Window(tmp_path, False)
    w.db.remember(dict(device_id="one", ip="127.0.0.1", name="Browser", kind="iPhone"))
    w.nav.setCurrentRow(9)
    app.processEvents()
    saved = w.body.widget().findChild(QListWidget, "savedDevices")
    assert saved.count() == 1
    saved.setCurrentRow(0)
    monkeypatch.setattr("ui.dashboard.ask", lambda *_: "Renamed")
    buttons = {x.text(): x for x in w.body.widget().findChildren(QPushButton)}
    buttons["Rename"].click()
    assert w.db.saved_devices()[0][1] == "Renamed"
    monkeypatch.setattr("ui.dashboard.yes", lambda *_: True)
    buttons["Forget device"].click()
    assert saved.count() == 0 and not w.db.saved_devices()
    w.close()


def test_save_through_devices_page(tmp_path):
    from fastapi.testclient import TestClient
    from main import QApplication, Window, Bridge
    from PySide6.QtWidgets import QListWidget, QPushButton

    app = QApplication.instance() or QApplication([])
    w = Window(tmp_path, False)
    b = w.b = Bridge(w.lib.root, "127.0.0.1:18231", w.db)
    try:
        with TestClient(b.app, base_url=b.origin, client=("127.0.0.1", 50)) as c:
            key = c.post(
                "/pair",
                headers={"origin": b.origin, "x-key": b.code, "user-agent": "iPhone"},
            ).json()
            w.nav.setCurrentRow(9)
            app.processEvents()
            page = w.body.widget()
            saved = page.findChild(QListWidget, "savedDevices")
            pending = next(x for x in page.findChildren(QListWidget) if x != saved)
            assert not saved.count()
            pending.setCurrentRow(0)
            next(
                x for x in page.findChildren(QPushButton) if x.text() == "Allow"
            ).click()
            assert b.valid(key)
            assert saved.count() == 1 and "iPhone" in saved.item(0).text()
    finally:
        w.b = None
        w.close()
