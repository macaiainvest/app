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
"""Automatic dependency verification and installation.

Reads ``requirements.txt``, checks which packages are missing/outdated and
installs them silently via ``pip``, reporting progress through callbacks so
the startup window can display a progress bar.
"""

import importlib.metadata
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, List, Optional

from utils.logger import get_logger

logger = get_logger(__name__)

REQUIREMENTS_FILE = Path(__file__).resolve().parent.parent / "requirements.txt"

# Some PyPI distribution names differ from their importable module name.
_IMPORT_NAME_OVERRIDES = {
    "python-dotenv": "dotenv",
    "PyQt6": "PyQt6",
    "scikit-learn": "sklearn",
    "PyInstaller": "PyInstaller.__main__",
}

# Heavy ML packages that may lack wheels for very recent Python versions.
# Their features (LSTM, Prophet forecasting) are optional and imported lazily,
# so a failed install must not block the rest of the application.
OPTIONAL_PACKAGES = {"tensorflow", "prophet"}


@dataclass
class Requirement:
    name: str
    version: Optional[str] = None

    @property
    def import_name(self) -> str:
        return _IMPORT_NAME_OVERRIDES.get(self.name, self.name.replace("-", "_"))

    @property
    def spec(self) -> str:
        return f"{self.name}=={self.version}" if self.version else self.name


ProgressCallback = Callable[[int, int, str], None]


def parse_requirements(path: Path = REQUIREMENTS_FILE) -> List[Requirement]:
    """Parse a pip-style requirements.txt file into Requirement objects."""
    requirements: List[Requirement] = []
    if not path.exists():
        logger.warning("requirements.txt not found at %s", path)
        return requirements

    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        match = re.match(r"^([A-Za-z0-9_.\-]+)\s*(==\s*([A-Za-z0-9_.\-]+))?", line)
        if not match:
            continue
        name = match.group(1)
        version = match.group(3)
        requirements.append(Requirement(name=name, version=version))
    return requirements


def is_installed(requirement: Requirement) -> bool:
    """Check whether a requirement is already importable/installed."""
    try:
        installed_version = importlib.metadata.version(requirement.name)
    except importlib.metadata.PackageNotFoundError:
        installed_version = None

    if requirement.version and installed_version != requirement.version:
        return False

    try:
        __import__(requirement.import_name)
        return True
    except ImportError:
        return False


def install_missing_dependencies(progress_callback: Optional[ProgressCallback] = None) -> List[str]:
    """Install all missing dependencies declared in requirements.txt.

    :param progress_callback: called with (current_index, total, message)
    :return: list of dependency names that failed to install
    """
    requirements = parse_requirements()
    total = len(requirements)
    failed: List[str] = []

    if total == 0:
        if progress_callback:
            progress_callback(1, 1, "Nessuna dipendenza da verificare.")
        return failed

    for index, requirement in enumerate(requirements, start=1):
        if progress_callback:
            progress_callback(index - 1, total, f"Verifica di {requirement.name}...")

        if is_installed(requirement):
            if progress_callback:
                progress_callback(index, total, f"{requirement.name} già installato.")
            continue

        if progress_callback:
            progress_callback(index - 1, total, f"Installazione di {requirement.name}...")

        result = subprocess.run(
            [
                sys.executable,
                "-m",
                "pip",
                "install",
                "--quiet",
                "--disable-pip-version-check",
                "--only-binary=:all:",
                requirement.spec,
            ],
            capture_output=True,
            text=True,
        )
        if result.returncode == 0:
            logger.info("Installed dependency: %s", requirement.spec)
        elif requirement.name in OPTIONAL_PACKAGES:
            logger.warning(
                "Dipendenza opzionale %s non disponibile per questa versione di Python; "
                "le funzionalità correlate saranno disabilitate.",
                requirement.spec,
            )
            failed.append(requirement.name)
        else:
            logger.error("Failed to install %s: %s", requirement.spec, result.stderr.strip())
            failed.append(requirement.name)

        if progress_callback:
            progress_callback(index, total, f"{requirement.name} completato.")

    return failed
