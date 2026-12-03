# Builds a macOS DMG on macOS.

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def run(command: list[str]) -> None:
    result = subprocess.run(command, cwd=PROJECT_ROOT)
    if result.returncode != 0:
        raise SystemExit(result.returncode)


def main() -> int:
    if sys.platform != "darwin":
        print("La build DMG macOS deve essere eseguita su macOS.")
        return 1

    run(
        [
            sys.executable,
            "-m",
            "PyInstaller",
            "--noconfirm",
            "--name",
            "MacaiaInvest",
            "--windowed",
            "--add-data",
            "logo.svg:.",
            "--add-data",
            "LICENSE:.",
            "--add-data",
            "docs:docs",
            "--add-data",
            "data/symbols.csv:data",
            "--collect-submodules",
            "statsmodels",
            "main.py",
        ]
    )

    download_dir = PROJECT_ROOT / "download"
    download_dir.mkdir(parents=True, exist_ok=True)
    dmg_path = download_dir / "MacaiaInvest.dmg"
    app_path = PROJECT_ROOT / "dist" / "MacaiaInvest.app"
    if dmg_path.exists():
        dmg_path.unlink()

    run(
        [
            "hdiutil",
            "create",
            "-volname",
            "MacaiaInvest",
            "-srcfolder",
            str(app_path),
            "-ov",
            "-format",
            "UDZO",
            str(dmg_path),
        ]
    )
    print(f"Build completata: {dmg_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
