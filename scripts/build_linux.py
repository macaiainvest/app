# Builds a distributable Flatpak bundle on Linux.

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def run(command: list[str]) -> None:
    result = subprocess.run(command, cwd=PROJECT_ROOT)
    if result.returncode != 0:
        raise SystemExit(result.returncode)


def main() -> int:
    if sys.platform.startswith("win"):
        print("La build Flatpak Linux deve essere eseguita su Linux.")
        return 1
    if sys.platform == "darwin":
        print("La build Flatpak Linux deve essere eseguita su Linux.")
        return 1

    flatpak_dir = PROJECT_ROOT / "build" / "flatpak"
    if flatpak_dir.exists():
        shutil.rmtree(flatpak_dir)
    flatpak_dir.mkdir(parents=True)

    run(
        [
            sys.executable,
            "-m",
            "PyInstaller",
            "--noconfirm",
            "--name",
            "MacaiaInvest",
            "--onefile",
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

    usr_bin = flatpak_dir / "files" / "bin"
    usr_bin.mkdir(parents=True)
    shutil.copy2(PROJECT_ROOT / "dist" / "MacaiaInvest", usr_bin / "MacaiaInvest")

    desktop = flatpak_dir / "MacaiaInvest.desktop"
    desktop.write_text(
        "[Desktop Entry]\n"
        "Type=Application\n"
        "Name=MacaiaInvest\n"
        "Exec=MacaiaInvest\n"
        "Icon=com.macaiainvest.MacaiaInvest\n"
        "Categories=Finance;\n"
        "Terminal=false\n",
        encoding="utf-8",
    )
    shutil.copy2(
        PROJECT_ROOT / "site" / "assets" / "favicon.svg",
        flatpak_dir / "com.macaiainvest.MacaiaInvest.svg",
    )

    manifest = PROJECT_ROOT / "com.macaiainvest.MacaiaInvest.json"
    manifest.write_text(
        '{\n'
        '  "app-id": "com.macaiainvest.MacaiaInvest",\n'
        '  "runtime": "org.freedesktop.Platform",\n'
        '  "runtime-version": "24.08",\n'
        '  "sdk": "org.freedesktop.Sdk",\n'
        '  "command": "MacaiaInvest",\n'
        '  "finish-args": [\n'
        '    "--share=network",\n'
        '    "--socket=x11",\n'
        '    "--socket=wayland",\n'
        '    "--device=dri",\n'
        '    "--filesystem=home"\n'
        '  ],\n'
        '  "modules": [{\n'
        '    "name": "macaia-invest",\n'
        '    "buildsystem": "simple",\n'
        '    "build-commands": [\n'
        '      "mkdir -p /app/bin /app/share/applications /app/share/icons/hicolor/scalable/apps",\n'
        '      "install -m 0755 files/bin/MacaiaInvest /app/bin/MacaiaInvest",\n'
        '      "install -m 0644 MacaiaInvest.desktop /app/share/applications/com.macaiainvest.MacaiaInvest.desktop",\n'
        '      "install -m 0644 com.macaiainvest.MacaiaInvest.svg /app/share/icons/hicolor/scalable/apps/com.macaiainvest.MacaiaInvest.svg"\n'
        '    ],\n'
        '    "sources": [{ "type": "dir", "path": "build/flatpak" }]\n'
        '  }]\n'
        '}\n',
        encoding="utf-8",
    )

    if not shutil.which("flatpak-builder"):
        print("Flatpak: flatpak-builder non trovato nel PATH.")
        print("Su Ubuntu/Debian: sudo apt install flatpak-builder")
        return 1

    download_dir = PROJECT_ROOT / "download"
    download_dir.mkdir(parents=True, exist_ok=True)
    output = download_dir / "MacaiaInvest-x86_64.flatpak"
    if output.exists():
        output.unlink()

    repo_dir = PROJECT_ROOT / "build" / "flatpak-repo"
    if repo_dir.exists():
        shutil.rmtree(repo_dir)

    run(
        [
            "flatpak-builder",
            "--force-clean",
            "--default-branch=stable",
            "--repo=" + str(repo_dir),
            "build/flatpak-build",
            str(manifest),
        ]
    )
    result = subprocess.run(
        ["flatpak", "build-bundle", str(repo_dir), str(output), "com.macaiainvest.MacaiaInvest", "stable"],
        cwd=PROJECT_ROOT,
    )
    if result.returncode != 0:
        return result.returncode
    output.chmod(0o755)
    print(f"Build completata: {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
