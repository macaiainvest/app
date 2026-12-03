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
"""Resolves filesystem paths correctly both when running from source and when
frozen into a standalone executable (PyInstaller)."""

from __future__ import annotations

import sys
from pathlib import Path


def get_app_dir() -> Path:
    """Directory for user-writable files (.env, database, logs).

    When frozen, this is the folder containing the executable, so user data
    persists next to it across runs. Otherwise it's the project root.
    """
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


def get_resource_dir() -> Path:
    """Directory for bundled read-only resources (logo, LICENSE, docs).

    When frozen with PyInstaller (onefile), resources are extracted to a
    temporary folder exposed as ``sys._MEIPASS``. Otherwise it's the project root.
    """
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS)  # type: ignore[attr-defined]
    return Path(__file__).resolve().parent.parent
