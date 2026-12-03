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
"""Startup window: shows logo + progress bar while dependencies are verified/installed."""

from __future__ import annotations

from PyQt6.QtCore import QThread, pyqtSignal
from PyQt6.QtSvgWidgets import QSvgWidget
from PyQt6.QtWidgets import QLabel, QProgressBar, QPushButton, QVBoxLayout, QWidget

from config.translations.i18n import tr
from utils.dependency_installer import install_missing_dependencies
from utils.error_handler import safe_slot
from utils.logger import get_logger
from utils.paths import get_resource_dir

logger = get_logger(__name__)

LOGO_PATH = get_resource_dir() / "logo.svg"


class InstallerThread(QThread):
    """Runs dependency installation in a background thread to keep the UI responsive."""

    progress = pyqtSignal(int, int, str)
    finished_ok = pyqtSignal(list)
    failed_with_error = pyqtSignal(str)

    def run(self) -> None:
        def callback(current: int, total: int, message: str) -> None:
            self.progress.emit(current, total, message)

        try:
            failed = install_missing_dependencies(progress_callback=callback)
            self.finished_ok.emit(failed)
        except Exception as exc:  # noqa: BLE001 - never let the worker thread crash silently
            logger.exception("Dependency installation failed unexpectedly")
            self.failed_with_error.emit(str(exc))
            self.finished_ok.emit([])


class StartupWindow(QWidget):
    """Splash-style window with logo, progress bar and status label."""

    installation_finished = pyqtSignal(list)

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle(tr("app.title"))
        self.setFixedSize(420, 320)
        self._build_ui()
        self._thread: InstallerThread | None = None

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setSpacing(16)

        if LOGO_PATH.exists():
            logo = QSvgWidget(str(LOGO_PATH))
            logo.setFixedSize(150, 150)
            layout.addWidget(logo, alignment=_center())
        else:
            layout.addWidget(QLabel("MacaiaInvest"), alignment=_center())

        self.status_label = QLabel(tr("startup.checking"))
        self.status_label.setWordWrap(True)
        layout.addWidget(self.status_label, alignment=_center())

        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        layout.addWidget(self.progress_bar)

        self.cancel_button = QPushButton(tr("startup.cancel"))
        self.cancel_button.clicked.connect(self._cancel)
        layout.addWidget(self.cancel_button, alignment=_center())

    def start(self) -> None:
        self._thread = InstallerThread()
        self._thread.progress.connect(self._on_progress)
        self._thread.finished_ok.connect(self._on_finished)
        self._thread.failed_with_error.connect(self._on_error)
        self._thread.start()

    def _on_progress(self, current: int, total: int, message: str) -> None:
        percent = int((current / total) * 100) if total else 100
        self.progress_bar.setValue(percent)
        self.status_label.setText(message)

    def _on_finished(self, failed: list) -> None:
        self.progress_bar.setValue(100)
        self.status_label.setText(tr("startup.done"))
        self.installation_finished.emit(failed)

    def _on_error(self, message: str) -> None:
        self.status_label.setText(tr("status.error", error=message))

    @safe_slot
    def _cancel(self) -> None:
        if self._thread and self._thread.isRunning():
            self._thread.terminate()
        self.close()


def _center():
    from PyQt6.QtCore import Qt

    return Qt.AlignmentFlag.AlignHCenter
