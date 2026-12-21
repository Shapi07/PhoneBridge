from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QHBoxLayout,
    QHeaderView,
    QInputDialog,
    QLabel,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from translations.labels import tr


def box(*items, h=False):
    w = QWidget()
    layout = (QHBoxLayout if h else QVBoxLayout)(w)
    layout.setContentsMargins(4, 4, 4, 4)
    layout.setSpacing(9)
    for item in items:
        if item is None:
            layout.addStretch()
        else:
            layout.addWidget(item)
    return w


def row(*items):
    return box(*items, h=True)


def label(text="", name=""):
    w = QLabel()
    w.setTextFormat(Qt.PlainText)
    w.setText(text)
    w.setObjectName(name)
    w.setWordWrap(True)
    w.setTextInteractionFlags(Qt.TextSelectableByMouse)
    return w


def button(title, fn, primary=False):
    w = QPushButton(title)
    if primary:
        w.setObjectName("primary")
    w.clicked.connect(lambda: fn())
    return w


def combo(values, initial=""):
    w = QComboBox()
    w.addItems(values)
    w.setCurrentText(initial)
    return w


def ask(w, prompt, value=""):
    s, ok = QInputDialog.getText(w, "PhoneBridge", tr(w, prompt), text=value)
    return s.strip() if ok else ""


def yes(w, text):
    return (
        QMessageBox.question(
            w,
            "PhoneBridge",
            tr(w, text),
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        == QMessageBox.Yes
    )


def table(headers, rows):
    t = QTableWidget(len(rows), len(headers))
    t.setHorizontalHeaderLabels(headers)
    t.setSelectionBehavior(QAbstractItemView.SelectRows)
    t.setEditTriggers(QAbstractItemView.NoEditTriggers)
    t.verticalHeader().hide()
    for i, values in enumerate(rows):
        for j, x in enumerate(values):
            item = QTableWidgetItem()
            item.setData(Qt.DisplayRole, x)
            t.setItem(i, j, item)
    t.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
    t.setSortingEnabled(True)
    t.sortByColumn(0, Qt.DescendingOrder)
    return t


def size(n):
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if n < 1000 or unit == "TB":
            return f"{n:.1f} {unit}"
        n /= 1000


def theme(light):
    bg, card, fg, muted, line = (
        ("#eef2fa", "#ffffff", "#10192d", "#425170", "#d3dbe8")
        if light
        else ("#0A0E17", "#131B2B", "#ffffff", "#94A3B8", "#253249")
    )
    return f"""
QWidget{{background:{bg};color:{fg};font:10pt 'Segoe UI'}}
QLabel#title{{font-size:24px;font-weight:700}}
QLabel#muted{{color:{muted}}}
QLabel#warning{{color:{"#914400" if light else "#fbbf24"}}}
QLabel#card,QLabel#drop,QAbstractItemView,QTextEdit,QLineEdit,QComboBox,QSpinBox,QHeaderView::section,QPlainTextEdit{{background:{card};border:1px solid {line};border-radius:12px;padding:9px;selection-background-color:#5154d6;selection-color:white}}
QLabel#drop{{border:2px dashed #6366f1;padding:25px}}
QPushButton{{background:{card};padding:9px 12px;border-radius:10px;border:1px solid {line}}}
QPushButton:hover{{border-color:#22d3ee}}
QPushButton#primary,QListWidget::item:selected{{background:#5154d6;color:white}}
QListWidget::item{{padding:7px;border-radius:8px}}
QPushButton:disabled{{color:{muted}}}
QTableView{{gridline-color:{line}}}
QToolTip{{background:{card};color:{fg}}}
"""
