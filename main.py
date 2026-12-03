# MacaiaInvest - A financial analysis tool
# Copyright (C) 2026 MacaiaInvest
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program. If not, see <https://www.gnu.org/licenses/>.
"""MacaiaInvest entry point.

Verifies/installs missing dependencies (with a startup progress window),
then launches the main PyQt6 application window.
"""

from __future__ import annotations

import sys


def _bootstrap_pyqt() -> bool:
    """Ensure PyQt6 itself is available before importing anything Qt-related."""
    try:
        from PyQt6.QtWidgets import QApplication  # noqa: F401

        return True
    except ImportError:
        import subprocess

        print("PyQt6 non trovato. Installazione in corso...")
        try:
            subprocess.check_call(
                [
                    sys.executable,
                    "-m",
                    "pip",
                    "install",
                    "--quiet",
                    "--disable-pip-version-check",
                    "--only-binary=:all:",
                    "--force-reinstall",
                    "PyQt6==6.11.0",
                ]
            )
            return True
        except subprocess.CalledProcessError as exc:
            print(f"Impossibile installare PyQt6: {exc}")
            return False


def main() -> int:
    if not _bootstrap_pyqt():
        return 1

    from PyQt6.QtWidgets import QApplication, QMessageBox

    from config.settings import settings
    from config.translations.i18n import set_current_language
    from ui.startup_window import StartupWindow
    from utils.error_handler import install_global_exception_handler
    from utils.logger import get_logger

    logger = get_logger(__name__)

    app = QApplication(sys.argv)
    app.setApplicationName("MacaiaInvest")
    app.setApplicationDisplayName("MacaiaInvest")
    app.setStyle("Fusion")
    from ui.styles import MAIN_STYLESHEET

    app.setStyleSheet(MAIN_STYLESHEET)
    set_current_language(settings.language)
    install_global_exception_handler()

    main_window_holder: dict = {}

    def launch_main_window(failed: list) -> None:
        if failed:
            print(f"Attenzione: alcune dipendenze non sono state installate: {failed}")
            required_failures = [name for name in failed if name not in {"prophet", "tensorflow"}]
            if required_failures:
                QMessageBox.critical(
                    None,
                    app.applicationName(),
                    "Impossibile avviare l'applicazione: installazione non riuscita per "
                    f"{', '.join(required_failures)}. Consultare i log.",
                )
                startup.close()
                app.quit()
                return
        try:
            from ui.main_window import MainWindow

            window = MainWindow()
            window.show()
            main_window_holder["window"] = window
        except Exception as exc:  # noqa: BLE001 - avoid a silent crash if the main window fails to build
            logger.exception("Impossibile avviare la finestra principale")
            QMessageBox.critical(
                None,
                app.applicationName(),
                f"Impossibile avviare l'applicazione:\n\n{exc}\n\nConsultare i log.",
            )
            app.quit()
            return
        startup.close()

    startup = StartupWindow()
    startup.installation_finished.connect(launch_main_window)
    startup.show()
    startup.start()

    return app.exec()


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:  # noqa: BLE001 - last-resort catch-all before/around Qt startup
        from utils.logger import get_logger

        get_logger("MacaiaInvest").critical("Errore fatale all'avvio", exc_info=True)
        print(f"Errore fatale all'avvio di MacaiaInvest: {exc}")
        sys.exit(1)
