import os
import sys

# Force le dossier courant dans sys.path (utile en exe PyInstaller)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from PySide6.QtWidgets import QApplication
from splash import SplashScreen
from main_window import MainWindow


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("DARTEL")

    splash = SplashScreen()
    window = MainWindow()

    def on_splash_done():
        splash.close()
        window.show()
        window.maybe_show_tutorial()

    splash.finished.connect(on_splash_done)
    splash.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
