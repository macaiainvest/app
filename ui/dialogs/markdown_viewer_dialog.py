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
"""In-app Markdown viewer used by Help -> Guide to render docs/guide_*.md files."""

from __future__ import annotations

from PyQt6.QtWidgets import QComboBox, QDialog, QHBoxLayout, QLabel, QPushButton, QTextBrowser, QVBoxLayout

from config.settings import SUPPORTED_LANGUAGES, settings
from config.translations.i18n import tr
from utils.paths import get_resource_dir

DOCS_DIR = get_resource_dir() / "docs"

_LANGUAGE_NAMES = {"it": "Italiano", "en": "English", "fr": "Français"}


class MarkdownViewerDialog(QDialog):
    """Renders a Markdown file inside the app, with a language switcher.

    Any Markdown file following the ``<basename>_<lang>.md`` naming
    convention placed in ``docs/`` can be viewed with this dialog (used for
    the user guide, and reusable for future documentation).
    """

    def __init__(self, basename: str, title: str, parent=None) -> None:
        super().__init__(parent)
        self.basename = basename
        self.setWindowTitle(title)
        self.resize(720, 640)
        self._build_ui()
        self._load_language(settings.language)

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)

        top_row = QHBoxLayout()
        top_row.addWidget(QLabel(tr("language.select")))
        self.language_combo = QComboBox()
        for code in SUPPORTED_LANGUAGES:
            self.language_combo.addItem(_LANGUAGE_NAMES.get(code, code), code)
        self.language_combo.currentIndexChanged.connect(self._on_language_changed)
        top_row.addWidget(self.language_combo)
        top_row.addStretch()
        layout.addLayout(top_row)

        self.browser = QTextBrowser()
        self.browser.setOpenExternalLinks(True)
        layout.addWidget(self.browser)

        close_button = QPushButton("OK")
        close_button.clicked.connect(self.accept)
        layout.addWidget(close_button)

    def _on_language_changed(self) -> None:
        language = self.language_combo.currentData()
        self._load_language(language)

    def _load_language(self, language: str) -> None:
        index = self.language_combo.findData(language)
        if index >= 0:
            self.language_combo.blockSignals(True)
            self.language_combo.setCurrentIndex(index)
            self.language_combo.blockSignals(False)

        path = DOCS_DIR / f"{self.basename}_{language}.md"
        if not path.exists():
            path = DOCS_DIR / f"{self.basename}_{SUPPORTED_LANGUAGES[0]}.md"

        if path.exists():
            self.browser.setMarkdown(path.read_text(encoding="utf-8"))
        else:
            self.browser.setPlainText(f"Documento non trovato: {path.name}")
