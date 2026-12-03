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
"""Dialog to switch the application's UI language (it/en/fr)."""

from __future__ import annotations

from PyQt6.QtWidgets import QComboBox, QDialog, QHBoxLayout, QLabel, QPushButton, QVBoxLayout

from config.settings import SUPPORTED_LANGUAGES, settings
from config.translations.i18n import tr

_LANGUAGE_NAMES = {"it": "Italiano", "en": "English", "fr": "Français"}


class LanguageDialog(QDialog):
    """Simple combo-box based dialog to pick the active UI language."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle(tr("language.title"))
        self.setMinimumWidth(300)
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel(tr("language.select")))

        self.combo = QComboBox()
        for code in SUPPORTED_LANGUAGES:
            self.combo.addItem(_LANGUAGE_NAMES.get(code, code), code)
        current_index = SUPPORTED_LANGUAGES.index(settings.language) if settings.language in SUPPORTED_LANGUAGES else 0
        self.combo.setCurrentIndex(current_index)
        layout.addWidget(self.combo)

        buttons = QHBoxLayout()
        ok_button = QPushButton("OK")
        ok_button.clicked.connect(self.accept)
        buttons.addWidget(ok_button)
        layout.addLayout(buttons)

    def selected_language(self) -> str:
        return self.combo.currentData()
