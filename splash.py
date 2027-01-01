import os
import sys
from PySide6.QtCore import Qt, QPropertyAnimation, QEasingCurve, QTimer, Signal, QUrl
from PySide6.QtGui import QPixmap, QFont, QGuiApplication
from PySide6.QtWidgets import QWidget, QLabel, QVBoxLayout, QGraphicsOpacityEffect
from PySide6.QtMultimedia import QSoundEffect


def resource_path(rel):
    """Chemin absolu d'une ressource, fonctionne en dev et en exe PyInstaller."""
    try:
        base = sys._MEIPASS
    except AttributeError:
        base = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base, rel)


def clamp(v, lo, hi):
    return max(lo, min(hi, v))


class SplashScreen(QWidget):
    finished = Signal()

    def __init__(self):
        super().__init__()
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
        self.setFixedSize(900, 560)
        self.setStyleSheet("background-color:#000000; border:2px solid #00C6FF;")
        self.setWindowOpacity(0.0)

        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignCenter)

        self.content = QWidget()
        self.content.setStyleSheet("background:transparent; border:none;")
        cl = QVBoxLayout(self.content)
        cl.setAlignment(Qt.AlignCenter)
        cl.setSpacing(18)

        self.logo_label = QLabel()
        self.logo_label.setAlignment(Qt.AlignCenter)
        self.logo_label.setStyleSheet("border:none;")
        self.logo_label.hide()

        self.text_label = QLabel("")
        self.text_label.setAlignment(Qt.AlignCenter)
        self.text_label.setStyleSheet("color:#FFFFFF; border:none;")
        self.text_label.setFont(QFont("Segoe UI", 24, QFont.Light))

        cl.addWidget(self.logo_label)
        cl.addWidget(self.text_label)
        layout.addWidget(self.content)

        self.effect = QGraphicsOpacityEffect(self.content)
        self.effect.setOpacity(0.0)
        self.content.setGraphicsEffect(self.effect)

        self.anim = None
        self._sounds = {}
        self._load_sounds()

        self._steps = [
            {"type": "text", "text": "CRÉÉ PAR LE STUDIO DARpot…", "hold": 800, "sound": "click"},
            {"type": "text", "text": "LE STUDIO PRÉSENTE", "hold": 700, "sound": "click"},
            {"type": "logo", "text": "DARTEL", "hold": 1500, "sound": "ding"},
        ]
        self._current = -1
        self._skipped = False
        self._emitted = False

        geo = QGuiApplication.primaryScreen().geometry()
        self.move(geo.center() - self.rect().center())

        self._win_anim = QPropertyAnimation(self, b"windowOpacity")
        self._win_anim.setDuration(250)
        self._win_anim.setStartValue(0.0)
        self._win_anim.setEndValue(1.0)
        self._win_anim.finished.connect(self._next_step)
        self._win_anim.start()

        QTimer.singleShot(50, lambda: self._play("startup"))

    def _load_sounds(self):
        for name in ("startup", "click", "ding"):
            path = resource_path(os.path.join("assets", "sounds", f"{name}.wav"))
            if os.path.exists(path):
                s = QSoundEffect(self)
                s.setSource(QUrl.fromLocalFile(path))
                s.setVolume(0.5)
                self._sounds[name] = s

    def _play(self, name):
        s = self._sounds.get(name)
        if s:
            s.play()

    def _next_step(self):
        if self._skipped:
            return
        self._current += 1
        if self._current >= len(self._steps):
            self._finish()
            return
        self._run_step(self._steps[self._current])

    def _load_logo(self):
        """Tente plusieurs chemins pour trouver le logo (robustesse)."""
        candidats = [
            os.path.join("assets", "logo.png"),
            os.path.join("assets", "logo.PNG"),
            os.path.join("assets", "logo.jpg"),
            os.path.join("assets", "logo.jpeg"),
            "logo.png",
        ]
        for rel in candidats:
            p = resource_path(rel)
            if os.path.exists(p):
                pix = QPixmap(p)
                if not pix.isNull():
                    return pix
        return QPixmap()  # pixmap null si introuvable

    def _run_step(self, step):
        if step["type"] == "logo":
            pix = self._load_logo()
            if not pix.isNull():
                self.logo_label.setPixmap(pix.scaledToHeight(190, Qt.SmoothTransformation))
                self.logo_label.show()
            else:
                self.logo_label.hide()
            self.text_label.setText(step["text"])
            self.text_label.setFont(QFont("Segoe UI", 30, QFont.Bold))
            fade_in = 1000
        else:
            self.logo_label.hide()
            self.text_label.setText(step["text"])
            self.text_label.setFont(QFont("Segoe UI", 24, QFont.Light))
            fade_in = clamp(len(step["text"]) * 40, 800, 2500)

        self.effect.setOpacity(0.0)
        self._fade(0.0, 1.0, fade_in, lambda: self._hold(step))

    def _hold(self, step):
        if self._skipped:
            return
        self._play(step.get("sound"))
        QTimer.singleShot(step["hold"], self._fade_out)

    def _fade_out(self):
        if self._skipped:
            return
        self._fade(1.0, 0.0, 400, self._next_step)

    def _fade(self, start, end, duration, on_done=None):
        self.anim = QPropertyAnimation(self.effect, b"opacity")
        self.anim.setDuration(int(duration))
        self.anim.setStartValue(start)
        self.anim.setEndValue(end)
        self.anim.setEasingCurve(QEasingCurve.InOutQuad)
        if on_done:
            self.anim.finished.connect(on_done)
        self.anim.start()

    def _finish(self):
        if self._skipped and self._emitted:
            return
        self._skipped = True
        if self.anim:
            self.anim.stop()
        for s in self._sounds.values():
            s.stop()
        self._win_anim = QPropertyAnimation(self, b"windowOpacity")
        self._win_anim.setDuration(200)
        self._win_anim.setStartValue(self.windowOpacity())
        self._win_anim.setEndValue(0.0)
        self._win_anim.finished.connect(self._emit_finished)
        self._win_anim.start()

    def _emit_finished(self):
        if self._emitted:
            return
        self._emitted = True
        self.finished.emit()

    def mousePressEvent(self, e):
        self._finish()

    def keyPressEvent(self, e):
        self._finish()
