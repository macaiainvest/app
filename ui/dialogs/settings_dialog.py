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
"""Dialog to set/edit Finnhub and Mistral AI API tokens."""

from __future__ import annotations

from PyQt6.QtWidgets import QDialog, QFormLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton, QVBoxLayout

from config.settings import settings
from config.translations.i18n import tr
from utils.error_handler import safe_slot


class SettingsDialog(QDialog):
    """Dialog for entering/updating the Finnhub and Mistral API keys."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle(tr("settings.title"))
        self.setMinimumWidth(400)
        self._build_ui()
        self._update_provider_status()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        form = QFormLayout()

        self.finnhub_edit = QLineEdit(settings.finnhub_api_key or "")
        self.finnhub_edit.setEchoMode(QLineEdit.EchoMode.Password)
        self.finnhub_edit.setClearButtonEnabled(True)
        self.finnhub_toggle = QPushButton(tr("settings.token.show"))
        self.finnhub_toggle.setCheckable(True)
        self.finnhub_toggle.toggled.connect(
            lambda visible: self._set_token_visibility(self.finnhub_edit, self.finnhub_toggle, visible)
        )
        finnhub_row = QHBoxLayout()
        finnhub_row.addWidget(self.finnhub_edit)
        finnhub_row.addWidget(self.finnhub_toggle)
        form.addRow(tr("settings.finnhub"), finnhub_row)

        self.mistral_edit = QLineEdit(settings.mistral_api_key or "")
        self.mistral_edit.setEchoMode(QLineEdit.EchoMode.Password)
        self.mistral_edit.setClearButtonEnabled(True)
        self.mistral_toggle = QPushButton(tr("settings.token.show"))
        self.mistral_toggle.setCheckable(True)
        self.mistral_toggle.toggled.connect(
            lambda visible: self._set_token_visibility(self.mistral_edit, self.mistral_toggle, visible)
        )
        mistral_row = QHBoxLayout()
        mistral_row.addWidget(self.mistral_edit)
        mistral_row.addWidget(self.mistral_toggle)
        form.addRow(tr("settings.mistral"), mistral_row)

        self.provider_status = QLabel()
        self.provider_status.setWordWrap(True)
        form.addRow(self.provider_status)

        layout.addLayout(form)
        self.finnhub_edit.textChanged.connect(self._update_provider_status)
        self.mistral_edit.textChanged.connect(self._update_provider_status)

        buttons = QHBoxLayout()
        save_button = QPushButton(tr("settings.save"))
        save_button.clicked.connect(self._save)
        cancel_button = QPushButton(tr("settings.cancel"))
        cancel_button.clicked.connect(self.reject)
        buttons.addWidget(save_button)
        buttons.addWidget(cancel_button)
        layout.addLayout(buttons)

    @staticmethod
    def _set_token_visibility(edit: QLineEdit, button: QPushButton, visible: bool) -> None:
        edit.setEchoMode(QLineEdit.EchoMode.Normal if visible else QLineEdit.EchoMode.Password)
        button.setText(tr("settings.token.hide" if visible else "settings.token.show"))

    def _update_provider_status(self) -> None:
        finnhub_status = (
            tr("settings.finnhub.configured")
            if self.finnhub_edit.text().strip()
            else tr("settings.finnhub.fallback")
        )
        mistral_status = (
            tr("settings.mistral.configured")
            if self.mistral_edit.text().strip()
            else tr("settings.mistral.fallback")
        )
        self.provider_status.setText(f"{finnhub_status}\n{mistral_status}")

    @safe_slot
    def _save(self) -> None:
        settings.set_finnhub_api_key(self.finnhub_edit.text().strip())
        settings.set_mistral_api_key(self.mistral_edit.text().strip())
        self.accept()
