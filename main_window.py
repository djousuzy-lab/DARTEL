import os
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QButtonGroup,
    QStackedWidget, QLabel, QLineEdit, QFileDialog, QTableWidget, QTableWidgetItem,
    QProgressBar, QStatusBar, QMessageBox, QHeaderView, QSpinBox, QFormLayout,
    QAbstractItemView, QDialog, QApplication, QMenu
)

from config import load_config, save_config
from downloader import DownloadWorker

DARK_QSS = """
QMainWindow, QWidget { background-color:#0A192F; color:#FFFFFF; font-family:'Segoe UI'; font-size:13px; }
#sidebar { background-color:#112240; }
#navbtn { text-align:left; padding:10px; border:none; border-radius:8px; background:transparent; color:#94A3B8; }
#navbtn:hover { background:#1B2A4A; color:#FFFFFF; }
#navbtn:checked { background:qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 #0051D5, stop:1 #00C6FF); color:#FFFFFF; font-weight:bold; }
QLineEdit { background:#1B2A4A; border:1px solid #1B2A4A; border-radius:8px; padding:10px; color:#FFFFFF; }
QLineEdit:focus { border:1px solid #00C6FF; }
QPushButton { background:#1B2A4A; color:#FFFFFF; border:none; border-radius:8px; padding:10px 16px; }
QPushButton:hover { background:#24365E; }
#primary { background:qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 #0051D5, stop:1 #00C6FF); font-weight:bold; font-size:15px; padding:14px; }
#primary:disabled { background:#1B2A4A; color:#555555; }
QTableWidget { background:#112240; border:none; gridline-color:#1B2A4A; }
QHeaderView::section { background:#112240; color:#94A3B8; border:none; padding:8px; }
QProgressBar { background:#1B2A4A; border:none; border-radius:6px; text-align:center; color:#FFFFFF; height:20px; }
QProgressBar::chunk { border-radius:6px; background:qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 #0051D5, stop:1 #00C6FF); }
QStatusBar { background:#112240; color:#94A3B8; }
QSpinBox { background:#1B2A4A; border:none; border-radius:6px; padding:6px; color:#FFFFFF; }
"""


def human_size(n):
    if not n or n <= 0:
        return "—"
    for unit in ("o", "Ko", "Mo", "Go", "To"):
        if n < 1024:
            return f"{n:.1f} {unit}"
        n /= 1024
    return f"{n:.1f} To"


def human_speed(n):
    if not n or n <= 0:
        return "—"
    return human_size(n) + "/s"


class TutorialDialog(QDialog):
    PAGES = [
        ("1. Copier et coller le lien",
         "Sur YouTube, cliquez sur « Partager » puis « Copier le lien ».\n\nRevenez dans DARTEL, collez ce lien dans le champ prévu en haut de l'onglet Principal, puis cliquez sur Télécharger."),
        ("2. Choisir le dossier de destination",
         "Par défaut, DARTEL enregistre vos vidéos dans Téléchargements\\DARTEL.\n\nVous pouvez changer ce dossier à tout moment depuis l'onglet Paramètres."),
        ("3. Lancer le téléchargement",
         "Cliquez sur « Télécharger la vidéo » (ou appuyez sur Entrée).\n\nLa vidéo apparaît dans l'onglet Téléchargements et commence à se télécharger."),
        ("4. Suivre et contrôler",
         "Chaque téléchargement possède sa propre jauge de progression.\n\nVous pouvez mettre en pause, reprendre ou arrêter à tout moment. Même si la connexion ralentit, DARTEL attend et reprend automatiquement."),
        ("5. Tout est prêt !",
         "Vous pouvez maintenant télécharger vos vidéos.\n\nCe mode d'emploi reste disponible à tout moment dans l'onglet Aide."),
    ]

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Mode d'emploi DARTEL")
        self.setFixedSize(700, 520)
        self.setStyleSheet(DARK_QSS)

        lay = QVBoxLayout(self)
        self.title = QLabel()
        self.title.setStyleSheet("font-size:20px; font-weight:bold;")
        lay.addWidget(self.title)

        self.stack = QStackedWidget()
        for _, body in self.PAGES:
            page = QWidget()
            pl = QVBoxLayout(page)
            b = QLabel(body)
            b.setWordWrap(True)
            b.setStyleSheet("color:#94A3B8; font-size:14px;")
            pl.addWidget(b)
            pl.addStretch(1)
            self.stack.addWidget(page)
        lay.addWidget(self.stack, 1)

        row = QHBoxLayout()
        self.dots = QLabel()
        row.addWidget(self.dots)
        row.addStretch(1)
        self.btn_prev = QPushButton("◀ Précédent")
        self.btn_prev.clicked.connect(self.prev)
        self.btn_next = QPushButton("Suivant ▶")
        self.btn_next.clicked.connect(self.next)
        row.addWidget(self.btn_prev)
        row.addWidget(self.btn_next)
        lay.addLayout(row)

        self.idx = 0
        self.update_ui()

    def update_ui(self):
        self.title.setText(self.PAGES[self.idx][0])
        self.stack.setCurrentIndex(self.idx)
        dots = []
        for i in range(len(self.PAGES)):
            dots.append("●" if i == self.idx else "○")
        self.dots.setText("  ".join(dots))
        self.btn_prev.setEnabled(self.idx > 0)
        self.btn_next.setText("Terminer" if self.idx == len(self.PAGES) - 1 else "Suivant ▶")

    def prev(self):
        if self.idx > 0:
            self.idx -= 1
            self.update_ui()

    def next(self):
        if self.idx < len(self.PAGES) - 1:
            self.idx += 1
            self.update_ui()
        else:
            self.accept()


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.cfg = load_config()
        self.setWindowTitle("DARTEL — Téléchargeur vidéo")
        self.resize(1100, 700)
        self.setStyleSheet(DARK_QSS)

        central = QWidget()
        self.setCentralWidget(central)
        root = QHBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        side = QWidget()
        side.setObjectName("sidebar")
        side.setFixedWidth(190)
        sl = QVBoxLayout(side)
        sl.setContentsMargins(10, 16, 10, 16)
        sl.setSpacing(8)

        self.nav_buttons = []
        self.btn_group = QButtonGroup(self)
        self.btn_group.setExclusive(True)
        labels = ["🏠  Principal", "📥  Téléchargements", "⚙  Paramètres", "❓  Aide"]
        for i, lab in enumerate(labels):
            b = QPushButton(lab)
            b.setObjectName("navbtn")
            b.setCheckable(True)
            b.setCursor(Qt.PointingHandCursor)
            b.clicked.connect(lambda _, idx=i: self.switch_tab(idx))
            sl.addWidget(b)
            self.btn_group.addButton(b, i)
            self.nav_buttons.append(b)
        sl.addStretch(1)
        root.addWidget(side)

        self.stack = QStackedWidget()
        root.addWidget(self.stack, 1)
        self.stack.addWidget(self.build_principal())
        self.stack.addWidget(self.build_downloads())
        self.stack.addWidget(self.build_settings())
        self.stack.addWidget(self.build_help())

        self.status = QStatusBar()
        self.setStatusBar(self.status)
        self.status_label = QLabel("0 téléchargement · 0 actif")
        self.status.addWidget(self.status_label)

        self.nav_buttons[0].setChecked(True)

        self.tasks = []
        self.max_concurrent = self.cfg["max_concurrent"]

    # ---------- Onglet Principal ----------
    def build_principal(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(30, 30, 30, 30)
        lay.setSpacing(18)

        title = QLabel("Télécharger une vidéo YouTube")
        title.setStyleSheet("font-size:22px; font-weight:bold;")
        lay.addWidget(title)

        row = QHBoxLayout()
        self.link_edit = QLineEdit()
        self.link_edit.setPlaceholderText("Collez votre lien YouTube ici...")
        self.link_edit.textChanged.connect(self.on_link_changed)
        row.addWidget(self.link_edit, 1)
        btn_paste = QPushButton("Coller")
        btn_paste.clicked.connect(self.paste_link)
        row.addWidget(btn_paste)
        lay.addLayout(row)

        dest_row = QHBoxLayout()
        dest_row.addWidget(QLabel("Destination :"))
        self.dest_label = QLabel(self.cfg["download_dir"])
        self.dest_label.setStyleSheet("color:#94A3B8;")
        dest_row.addWidget(self.dest_label, 1)
        btn_dest = QPushButton("Modifier")
        btn_dest.clicked.connect(self.change_dest)
        dest_row.addWidget(btn_dest)
        lay.addLayout(dest_row)

        self.dl_btn = QPushButton("⬇  Télécharger la vidéo")
        self.dl_btn.setObjectName("primary")
        self.dl_btn.setEnabled(False)
        self.dl_btn.clicked.connect(self.start_download)
        lay.addWidget(self.dl_btn)

        lay.addStretch(1)
        return w

    def on_link_changed(self, text):
        t = text.strip()
        valid = bool(t) and ("youtube.com" in t or "youtu.be" in t)
        self.dl_btn.setEnabled(valid)

    def paste_link(self):
        cb = QApplication.clipboard()
        self.link_edit.setText(cb.text())

    def change_dest(self):
        d = QFileDialog.getExistingDirectory(self, "Choisir le dossier de destination", self.cfg["download_dir"])
        if d:
            self.cfg["download_dir"] = d
            save_config(self.cfg)
            self.dest_label.setText(d)
            if hasattr(self, "set_dir"):
                self.set_dir.setText(d)

    # ---------- Onglet Téléchargements ----------
    def build_downloads(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(20, 20, 20, 20)

        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(["Nom", "Taille", "Progression", "Vitesse", "Statut"])
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.verticalHeader().setVisible(False)
        self.table.setContextMenuPolicy(Qt.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self.table_menu)
        lay.addWidget(self.table)
        return w

    def table_menu(self, pos):
        row = self.table.currentRow()
        if row < 0:
            return
        task = next((t for t in self.tasks if t.get("row") == row and t["state"] != "removed"), None)
        if not task:
            return
        menu = QMenu(self)
        if task["state"] == "running":
            menu.addAction("⏸ Mettre en pause", lambda: self.pause_task(task))
        if task["state"] == "paused":
            menu.addAction("▶ Reprendre", lambda: self.resume_task(task))
        menu.addAction("⛔ Supprimer", lambda: self.remove_task(task))
        menu.exec(self.table.viewport().mapToGlobal(pos))

    # ---------- Onglet Paramètres ----------
    def build_settings(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(30, 30, 30, 30)

        title = QLabel("Paramètres")
        title.setStyleSheet("font-size:22px; font-weight:bold;")
        lay.addWidget(title)

        form = QFormLayout()
        self.set_dir = QLabel(self.cfg["download_dir"])
        self.set_dir.setStyleSheet("color:#94A3B8;")
        btn = QPushButton("Parcourir")
        btn.clicked.connect(self.change_dest)
        form.addRow("Dossier de destination", self.set_dir)
        form.addRow("", btn)

        self.set_concurrent = QSpinBox()
        self.set_concurrent.setRange(1, 10)
        self.set_concurrent.setValue(self.cfg["max_concurrent"])
        self.set_concurrent.valueChanged.connect(self.save_concurrent)
        form.addRow("Téléchargements simultanés", self.set_concurrent)

        lay.addLayout(form)
        lay.addStretch(1)
        return w

    def save_concurrent(self, v):
        self.cfg["max_concurrent"] = v
        self.max_concurrent = v
        save_config(self.cfg)

    # ---------- Onglet Aide ----------
    def build_help(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(30, 30, 30, 30)
        lay.setSpacing(14)

        title = QLabel("Aide & Mode d'emploi")
        title.setStyleSheet("font-size:22px; font-weight:bold;")
        lay.addWidget(title)

        btn_tut = QPushButton("▶ Revoir le mode d'emploi")
        btn_tut.clicked.connect(self.show_tutorial)
        lay.addWidget(btn_tut)

        about = QLabel(
            "DARTEL — Téléchargeur vidéo · v0.1.0\n"
            "Créé par le Studio DARpot\n\n"
            "Raccourcis : Ctrl+V (coller) · Entrée (télécharger) · Ctrl+1..4 (onglets)"
        )
        about.setStyleSheet("color:#94A3B8;")
        lay.addWidget(about)
        lay.addStretch(1)
        return w

    # ---------- Navigation ----------
    def switch_tab(self, idx):
        self.stack.setCurrentIndex(idx)
        self.nav_buttons[idx].setChecked(True)

    # ---------- Téléchargement ----------
    def start_download(self):
        url = self.link_edit.text().strip()
        if not url:
            return
        row = self.table.rowCount()
        self.table.insertRow(row)

        title_item = QTableWidgetItem("Chargement du titre…")
        self.table.setItem(row, 0, title_item)
        self.table.setItem(row, 1, QTableWidgetItem("—"))

        bar = QProgressBar()
        bar.setValue(0)
        self.table.setCellWidget(row, 2, bar)

        self.table.setItem(row, 3, QTableWidgetItem("—"))
        self.table.setItem(row, 4, QTableWidgetItem("En attente"))

        task = {
            "url": url,
            "title": "Chargement du titre…",
            "worker": None,
            "state": "waiting",
            "total": 0,
            "downloaded": 0,
            "row": row,
            "bar": bar,
        }
        self.tasks.append(task)
        self.link_edit.clear()
        self.switch_tab(1)
        self.maybe_start()
        self.update_status()

    def maybe_start(self):
        active = sum(1 for t in self.tasks if t["state"] == "running")
        for t in self.tasks:
            if active >= self.max_concurrent:
                break
            if t["state"] == "waiting":
                self.start_task(t)
                active += 1

    def start_task(self, task):
        w = DownloadWorker(task["url"], self.cfg["download_dir"])
        task["worker"] = w
        task["state"] = "running"
        w.progress.connect(lambda d, t=task: self.on_progress(t, d))
        w.finished_ok.connect(lambda t=task: self.on_finished(t))
        w.failed.connect(lambda msg, t=task: self.on_failed(t, msg))
        w.paused.connect(lambda t=task: self.on_paused(t))
        w.stopped.connect(lambda t=task: self.on_stopped(t))
        w.start()
        self.table.setItem(task["row"], 4, QTableWidgetItem("Actif"))
        self.update_status()

    def on_progress(self, task, d):
        row = task["row"]
        if d.get("title"):
            task["title"] = d["title"]
            self.table.setItem(row, 0, QTableWidgetItem(d["title"]))
        total = d["total"]
        done = d["downloaded"]
        task["total"] = total
        task["downloaded"] = done
        bar = task["bar"]
        if total > 0:
            pct = int(done * 100 / total)
            bar.setValue(pct)
            bar.setFormat(f"{pct} %")
            self.table.setItem(row, 1, QTableWidgetItem(human_size(total)))
        self.table.setItem(row, 3, QTableWidgetItem(human_speed(d.get("speed"))))

    def on_finished(self, task):
        task["state"] = "done"
        bar = task["bar"]
        bar.setValue(100)
        bar.setFormat("Terminé")
        self.table.setItem(task["row"], 4, QTableWidgetItem("Terminé"))
        self.maybe_start()
        self.update_status()

    def on_failed(self, task, msg):
        task["state"] = "error"
        self.table.setItem(task["row"], 4, QTableWidgetItem("Erreur"))
        self.maybe_start()
        self.update_status()

    def on_paused(self, task):
        task["state"] = "paused"
        task["bar"].setStyleSheet(
            "QProgressBar { background:#1B2A4A; border:none; border-radius:6px; text-align:center; color:#FFFFFF; }"
            "QProgressBar::chunk { border-radius:6px; background:#F39C12; }"
        )
        self.table.setItem(task["row"], 4, QTableWidgetItem("Pause"))
        self.maybe_start()
        self.update_status()

    def on_stopped(self, task):
        task["state"] = "removed"
        self.table.setRowHidden(task["row"], True)
        self.maybe_start()
        self.update_status()

    def pause_task(self, task):
        if task["worker"]:
            task["worker"].pause()

    def resume_task(self, task):
        task["state"] = "waiting"
        task["bar"].setStyleSheet("")
        self.table.setItem(task["row"], 4, QTableWidgetItem("En attente"))
        self.maybe_start()

    def remove_task(self, task):
        if task["worker"] and task["worker"].isRunning():
            task["worker"].stop()
        else:
            task["state"] = "removed"
            self.table.setRowHidden(task["row"], True)
        self.update_status()

    def update_status(self):
        total = sum(1 for t in self.tasks if t["state"] != "removed")
        active = sum(1 for t in self.tasks if t["state"] == "running")
        self.status_label.setText(f"{total} téléchargement(s) · {active} actif(s)")

    # ---------- Tutoriel ----------
    def maybe_show_tutorial(self):
        if not self.cfg.get("first_run_done"):
            self.show_tutorial()
            self.cfg["first_run_done"] = True
            save_config(self.cfg)

    def show_tutorial(self):
        dlg = TutorialDialog(self)
        dlg.exec()