from PIL import Image, ImageOps, ImageQt
from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QKeySequence, QPixmap, QShortcut
from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer
from PySide6.QtMultimediaWidgets import QVideoWidget
from PySide6.QtWidgets import QDialog, QScrollArea, QSlider

from core.storage import kind
from translations.labels import tr
from ui.common import box, button, combo, label, row


def viewer(w, paths, p):
    dialog = QDialog(w)
    dialog.resize(1024, 760)
    dialog.setWindowTitle(p.name)
    full = button(
        "⛶",
        lambda: (
            dialog.showNormal() if dialog.isFullScreen() else dialog.showFullScreen()
        ),
    )
    QShortcut(QKeySequence("F11"), dialog, activated=full.click)
    if kind(p) == "Videos":
        video = QVideoWidget()
        player = QMediaPlayer(dialog)
        audio = QAudioOutput(dialog)
        player.setAudioOutput(audio)
        player.setVideoOutput(video)
        seek = QSlider(Qt.Horizontal)
        vol = QSlider(Qt.Horizontal)
        vol.setRange(0, 100)
        vol.setValue(80)
        audio.setVolume(0.8)
        vol.valueChanged.connect(lambda x: audio.setVolume(x / 100))
        speed = combo(["0.5", "1", "1.5", "2"], "1")
        speed.currentTextChanged.connect(lambda s: player.setPlaybackRate(float(s)))
        player.durationChanged.connect(lambda n: seek.setMaximum(n))
        player.positionChanged.connect(seek.setValue)
        seek.sliderMoved.connect(player.setPosition)
        error = label()
        player.errorOccurred.connect(lambda *_: error.setText(player.errorString()))
        body = box(
            video,
            error,
            seek,
            row(
                button(
                    "▶ / Ⅱ",
                    lambda: player.pause() if player.isPlaying() else player.play(),
                ),
                label(tr(w, "Volume")),
                vol,
                speed,
                full,
            ),
        )
        player.setSource(QUrl.fromLocalFile(str(p)))
        player.play()
    else:
        paths = [x for x in paths if kind(x) == "Photos"]
        index = paths.index(p)
        area = QScrollArea()
        area.setAlignment(Qt.AlignCenter)
        pic = label()
        area.setWidget(pic)
        scale = 1
        original = None

        def show(step=0, factor=None):
            nonlocal index, scale, original
            if factor is None:
                index = (index + step) % len(paths)
                dialog.setWindowTitle(paths[index].name)
                with Image.open(paths[index]) as im:
                    im.thumbnail((5000, 5000))
                    original = QPixmap.fromImage(
                        ImageQt.ImageQt(ImageOps.exif_transpose(im).convert("RGBA"))
                    )
                scale = min(930 / original.width(), 620 / original.height(), 1)
            else:
                scale = max(
                    0.02,
                    min(
                        scale * factor, 6500 / max(original.width(), original.height())
                    ),
                )
            pic.setPixmap(
                original.scaledToWidth(
                    max(1, int(original.width() * scale)), Qt.SmoothTransformation
                )
            )
            pic.adjustSize()

        QShortcut(QKeySequence("Left"), dialog, activated=lambda: show(-1))
        QShortcut(QKeySequence("Right"), dialog, activated=lambda: show(1))
        QShortcut(QKeySequence("+"), dialog, activated=lambda: show(factor=1.25))
        QShortcut(QKeySequence("-"), dialog, activated=lambda: show(factor=0.8))
        show()
        body = box(
            area,
            row(
                button("←", lambda: show(-1)),
                button("−", lambda: show(factor=0.8)),
                button("+", lambda: show(factor=1.25)),
                button("→", lambda: show(1)),
                full,
            ),
        )
    dialog.setLayout(body.layout())
    dialog.exec()
    if kind(p) == "Videos":
        player.stop()
    dialog.deleteLater()
