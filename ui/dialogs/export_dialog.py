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
"""Dialog to export loaded data to CSV or JSON."""

from __future__ import annotations

from PyQt6.QtWidgets import (
    QComboBox,
    QDialog,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
)

from config.translations.i18n import tr


class ExportDialog(QDialog):
    """Lets the user pick an export format and destination path."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle(tr("export.title"))
        self.setMinimumWidth(400)
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        form = QFormLayout()

        self.format_combo = QComboBox()
        self.format_combo.addItems(["CSV", "JSON"])
        form.addRow(tr("export.format"), self.format_combo)

        path_row = QHBoxLayout()
        self.path_edit = QLineEdit()
        browse_button = QPushButton(tr("export.browse"))
        browse_button.clicked.connect(self._browse)
        path_row.addWidget(self.path_edit)
        path_row.addWidget(browse_button)
        form.addRow(tr("export.path"), path_row)

        layout.addLayout(form)

        buttons = QHBoxLayout()
        run_button = QPushButton(tr("export.run"))
        run_button.clicked.connect(self.accept)
        buttons.addWidget(run_button)
        layout.addLayout(buttons)

    def _browse(self) -> None:
        extension = "CSV Files (*.csv)" if self.format_combo.currentText() == "CSV" else "JSON Files (*.json)"
        path, _ = QFileDialog.getSaveFileName(self, tr("export.title"), "", extension)
        if path:
            self.path_edit.setText(path)

    def selected_format(self) -> str:
        return self.format_combo.currentText()

    def selected_path(self) -> str:
        return self.path_edit.text().strip()
