import os
from PySide6.QtCore import QThread, Signal
import yt_dlp


class PauseException(Exception):
    pass


class StopException(Exception):
    pass


class DownloadWorker(QThread):
    progress = Signal(dict)
    finished_ok = Signal()
    failed = Signal(str)
    paused = Signal()
    stopped = Signal()

    def __init__(self, url, out_dir, parent=None):
        super().__init__(parent)
        self.url = url
        self.out_dir = out_dir
        self._state = "running"

    def pause(self):
        if self._state == "running":
            self._state = "pausing"

    def stop(self):
        self._state = "stopping"

    def _hook(self, d):
        if self._state == "pausing":
            raise PauseException()
        if self._state == "stopping":
            raise StopException()

        if d.get("status") == "downloading":
            total = d.get("total_bytes") or d.get("total_bytes_estimate") or 0
            done = d.get("downloaded_bytes") or 0
            speed = d.get("speed") or 0
            eta = d.get("eta") or 0
            title = (d.get("info_dict") or {}).get("title") or ""
            self.progress.emit({
                "downloaded": done,
                "total": total,
                "speed": speed,
                "eta": eta,
                "title": title,
            })

    def run(self):
        os.makedirs(self.out_dir, exist_ok=True)
        opts = {
            "outtmpl": os.path.join(self.out_dir, "%(title)s.%(ext)s"),
            "format": "best[ext=mp4]/best",
            "noplaylist": True,
            "continuedl": True,
            "retries": 10,
            "fragment_retries": 10,
            "quiet": True,
            "no_warnings": True,
            "noprogress": True,
            "progress_hooks": [self._hook],
        }
        try:
            with yt_dlp.YoutubeDL(opts) as ydl:
                ydl.download([self.url])
        except PauseException:
            self.paused.emit()
            return
        except StopException:
            self.stopped.emit()
            return
        except Exception as e:
            self.failed.emit(str(e))
            return
        self.finished_ok.emit()