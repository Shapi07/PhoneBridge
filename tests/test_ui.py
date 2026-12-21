import os

os.environ["QT_QPA_PLATFORM"] = "offscreen"


def test_ui(tmp_path):
    from main import QApplication, Window

    app = QApplication.instance() or QApplication([])
    w = Window(tmp_path, False)
    for i in range(w.nav.count()):
        w.nav.setCurrentRow(i)
        app.processEvents()
    w.close()
