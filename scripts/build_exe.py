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
"""Builds the standalone MacaiaInvest.exe with PyInstaller.

Usage:
    python scripts/build_exe.py

Requires `pyinstaller` installed in the active environment
(``pip install pyinstaller``). The resulting executable is written to
``MacaiaInvest.exe`` in the project root and can be run directly, without a
terminal or a pre-installed Python environment.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path
import shutil

PROJECT_ROOT = Path(__file__).resolve().parent.parent

PYINSTALLER_ARGS = [
    sys.executable,
    "-m",
    "PyInstaller",
    "--noconfirm",
    "--name",
    "MacaiaInvest",
    "--onefile",
    "--windowed",
    "--distpath",
    str(PROJECT_ROOT),
    "--add-data",
    "logo.svg;.",
    "--add-data",
    "LICENSE;.",
    "--add-data",
    "docs;docs",
    "--add-data",
    "data/symbols.csv;data",
    "--hidden-import",
    "PyQt6.QtSvgWidgets",
    "--hidden-import",
    "matplotlib.backends.backend_qtagg",
    "--collect-submodules",
    "statsmodels",
    "main.py",
]


def main() -> int:
    print("Building MacaiaInvest.exe with PyInstaller...")
    result = subprocess.run(PYINSTALLER_ARGS, cwd=PROJECT_ROOT)
    if result.returncode == 0:
        download_dir = PROJECT_ROOT / "download"
        download_dir.mkdir(parents=True, exist_ok=True)
        destination = download_dir / "MacaiaInvest.exe"
        shutil.copy2(PROJECT_ROOT / "MacaiaInvest.exe", destination)
        (PROJECT_ROOT / "MacaiaInvest.exe").unlink(missing_ok=True)
        print(f"\nBuild completato: {destination}")
    return result.returncode


if __name__ == "__main__":
    sys.exit(main())
