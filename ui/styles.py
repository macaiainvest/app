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
"""Shared Qt stylesheet (QSS) for MacaiaInvest."""

MAIN_STYLESHEET = """
* {
    font-family: "Segoe UI", "Inter", "Helvetica Neue", sans-serif;
    font-size: 12px;
}

QMainWindow, QDialog {
    background-color: #f4f7fb;
    color: #172033;
}

QMenuBar {
    background-color: #ffffff;
    color: #344054;
    border-bottom: 1px solid #e6ebf2;
    padding: 5px 8px;
}

QMenuBar::item {
    padding: 7px 10px;
    border-radius: 6px;
}

QMenuBar::item:selected {
    background-color: #eef4ff;
    color: #155eef;
}

QMenu {
    background-color: #ffffff;
    border: 1px solid #dfe6ef;
    border-radius: 8px;
    padding: 5px;
}

QMenu::item {
    padding: 7px 28px 7px 12px;
    border-radius: 5px;
}

QMenu::item:selected {
    background-color: #eef4ff;
    color: #155eef;
}

QWidget#appHeader {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                                stop:0 #ffffff, stop:1 #f8fbff);
    border: 1px solid #e7edf5;
    border-radius: 12px;
}

QWidget#watchlistCard, QWidget#chartCard {
    background-color: #ffffff;
    border: 1px solid #e7edf5;
    border-radius: 12px;
}

QLabel#appTitle {
    color: #101828;
    font-size: 18px;
    font-weight: 700;
}

QLabel#selectedAsset {
    color: #475467;
    font-size: 12px;
}

QLabel#statusLabel {
    color: #667085;
    background-color: #f8fafc;
    border: 1px solid #e9eef5;
    border-radius: 8px;
    padding: 6px 10px;
}

QPushButton {
    background-color: #ffffff;
    color: #344054;
    border: 1px solid #d0d5dd;
    border-radius: 8px;
    padding: 8px 13px;
    font-weight: 600;
}

QPushButton:hover {
    background-color: #f9fafb;
    border-color: #98a2b3;
}

QPushButton:pressed {
    background-color: #f2f4f7;
}

QPushButton:disabled {
    background-color: #f2f4f7;
    color: #98a2b3;
    border-color: #e4e7ec;
}

QPushButton[role="primary"] {
    background-color: #155eef;
    color: #ffffff;
    border: 1px solid #155eef;
}

QPushButton[role="primary"]:hover {
    background-color: #004eeb;
    border-color: #004eeb;
}

QPushButton[role="success"] {
    background-color: #067647;
    color: #ffffff;
    border: 1px solid #067647;
}

QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox {
    background-color: #ffffff;
    color: #344054;
    border: 1px solid #d0d5dd;
    border-radius: 8px;
    padding: 7px 9px;
    selection-background-color: #b2ccff;
}

QLineEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus, QComboBox:focus {
    border: 1px solid #84adff;
}

QPushButton:focus, QLineEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus,
QComboBox:focus, QTableWidget:focus {
    border: 2px solid #155eef;
}

QComboBox::drop-down {
    border: none;
    width: 28px;
}

QComboBox::down-arrow {
    image: none;
    border-left: 4px solid transparent;
    border-right: 4px solid transparent;
    border-top: 5px solid #667085;
    margin-right: 10px;
}

QTextEdit, QPlainTextEdit, QTableWidget {
    background-color: #ffffff;
    border: 1px solid #e4e7ec;
    border-radius: 8px;
}

QTextEdit {
    padding: 8px;
    color: #344054;
}

QTableWidget {
    gridline-color: #edf1f6;
    alternate-background-color: #fbfcfe;
    selection-background-color: #eaf2ff;
    selection-color: #175cd3;
}

QTableWidget::item {
    padding: 5px 7px;
    border: none;
}

QHeaderView::section {
    background-color: #f8fafc;
    color: #667085;
    border: none;
    border-right: 1px solid #edf1f6;
    border-bottom: 1px solid #e4e7ec;
    padding: 8px 7px;
    font-weight: 700;
}

QProgressBar {
    border: 1px solid #dfe5ee;
    border-radius: 7px;
    background-color: #edf1f6;
    text-align: center;
}

QProgressBar::chunk {
    background-color: #155eef;
    border-radius: 6px;
}

QSplitter::handle {
    background-color: #f4f7fb;
}

QSplitter::handle:horizontal {
    width: 8px;
}

QSplitter::handle:vertical {
    height: 8px;
}

QScrollBar:vertical {
    background: transparent;
    width: 10px;
    margin: 2px;
}

QScrollBar::handle:vertical {
    background: #cfd6e2;
    border-radius: 4px;
    min-height: 24px;
}

QScrollBar::handle:vertical:hover {
    background: #adb8c8;
}
"""

DARK_OVERRIDES = """
QMainWindow, QDialog, QWidget {
    background-color: #171b22;
    color: #e4e7ec;
}

QMenuBar, QMenu {
    background-color: #202630;
    color: #e4e7ec;
    border-color: #394150;
}

QMenuBar::item:selected, QMenu::item:selected {
    background-color: #29384f;
    color: #d6e4ff;
}

QWidget#appHeader, QWidget#watchlistCard, QWidget#chartCard,
QTextEdit, QPlainTextEdit, QTableWidget {
    background-color: #202630;
    color: #e4e7ec;
    border-color: #394150;
}

QLabel#appTitle { color: #f2f4f7; }
QLabel#selectedAsset, QLabel#statusLabel { color: #cbd5e1; }
QLabel#statusLabel { background-color: #202630; border-color: #394150; }

QPushButton, QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox {
    background-color: #202630;
    color: #e4e7ec;
    border-color: #475467;
}

QPushButton:hover { background-color: #29313d; border-color: #98a2b3; }
QPushButton:pressed { background-color: #111820; }
QPushButton:disabled { background-color: #202630; color: #667085; border-color: #344054; }
QPushButton[role="primary"] { background-color: #175cd3; color: #ffffff; border-color: #175cd3; }
QPushButton[role="primary"]:hover { background-color: #1849a9; border-color: #1849a9; }
QLineEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus, QComboBox:focus,
QPushButton:focus, QTableWidget:focus {
    border: 2px solid #84adff;
}

QTableWidget { gridline-color: #344054; alternate-background-color: #1b222c; }
QTableWidget::item:selected { background-color: #29384f; color: #f2f4f7; }
QHeaderView::section { background-color: #252d38; color: #cbd5e1; border-color: #394150; }
QProgressBar { background-color: #202630; border-color: #475467; color: #e4e7ec; }
QProgressBar::chunk { background-color: #528bff; }
QSplitter::handle { background-color: #171b22; }
QScrollBar::handle { background-color: #475467; }
QScrollBar::handle:hover { background-color: #667085; }
"""


def stylesheet_for_theme(theme: str) -> str:
    """Return the application stylesheet for a supported color theme."""
    if theme == "light":
        return MAIN_STYLESHEET
    if theme == "dark":
        return MAIN_STYLESHEET + DARK_OVERRIDES
    raise ValueError(f"Unsupported theme: {theme}")
