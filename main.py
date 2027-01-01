import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def _run_test():
    """Mode --test : vérifie que tous les modules s'importent, écrit le résultat dans un fichier."""
    result_file = os.path.join(os.path.dirname(os.path.abspath(sys.executable)), "test_result.txt")
    try:
        import splash
        import config
        import downloader
        import main_window
        from PySide6.QtWidgets import QApplication
        import yt_dlp
        with open(result_file, "w", encoding="utf-8") as f:
            f.write("TEST OK — splash, config, downloader, main_window, PySide6, yt_dlp chargés\n")
        sys.exit(0)
    except Exception as e:
        with open(result_file, "w", encoding="utf-8") as f:
            f.write(f"TEST FAIL — {type(e).__name__}: {e}\n")
        sys.exit(1)


if "--test" in sys.argv:
    _run_test()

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
