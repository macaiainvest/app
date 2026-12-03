"""Verify pinned build dependencies before running PyInstaller."""

from __future__ import annotations

import importlib.metadata
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from utils.dependency_installer import OPTIONAL_PACKAGES, is_installed, parse_requirements


def main() -> int:
    requirements = parse_requirements()
    requirements.extend(parse_requirements(PROJECT_ROOT / "requirements-build.txt"))
    missing: list[str] = []
    unavailable_optional: list[str] = []

    for requirement in requirements:
        if requirement.name in OPTIONAL_PACKAGES:
            try:
                version = importlib.metadata.version(requirement.name)
            except importlib.metadata.PackageNotFoundError:
                unavailable_optional.append(requirement.name)
                continue
            if requirement.version and version != requirement.version:
                unavailable_optional.append(requirement.name)
            continue

        if not is_installed(requirement):
            missing.append(requirement.spec)

    if unavailable_optional:
        print(f"Funzioni opzionali non disponibili: {', '.join(unavailable_optional)}")
    if missing:
        print(f"Dipendenze mancanti o danneggiate: {', '.join(missing)}", file=sys.stderr)
        return 1

    print("Dipendenze richieste per la build verificate.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
