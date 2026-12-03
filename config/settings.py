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
"""Application settings: API tokens and general configuration.

Tokens are stored in a `.env` file in the project root and can be edited at
runtime through the Settings dialog. Values are cached in memory and
persisted back to `.env` when updated.
"""

from __future__ import annotations

import os
from typing import Optional

from dotenv import load_dotenv, set_key

from utils.logger import get_logger
from utils.paths import get_app_dir

logger = get_logger(__name__)

PROJECT_ROOT = get_app_dir()
ENV_PATH = PROJECT_ROOT / ".env"

APP_NAME = "MacaiaInvest"
APP_VERSION = "2.1.0"
APP_AUTHOR = "MacaiaInvest"
DEFAULT_LANGUAGE = "it"
SUPPORTED_LANGUAGES = ["it", "en", "fr"]
DEFAULT_THEME = "light"
SUPPORTED_THEMES = ("light", "dark")

MISTRAL_MODEL = "mistral-medium"


class Settings:
    """Loads and persists application configuration values."""

    def __init__(self) -> None:
        if not ENV_PATH.exists():
            ENV_PATH.touch()
        load_dotenv(dotenv_path=ENV_PATH, override=True)
        self._language = os.getenv("APP_LANGUAGE", DEFAULT_LANGUAGE)
        theme = os.getenv("APP_THEME", DEFAULT_THEME).lower()
        self._theme = theme if theme in SUPPORTED_THEMES else DEFAULT_THEME

    @property
    def finnhub_api_key(self) -> Optional[str]:
        return os.getenv("FINNHUB_API_KEY") or None

    @property
    def mistral_api_key(self) -> Optional[str]:
        return os.getenv("MISTRAL_API_KEY") or None

    @property
    def language(self) -> str:
        return self._language if self._language in SUPPORTED_LANGUAGES else DEFAULT_LANGUAGE

    @property
    def theme(self) -> str:
        return self._theme

    def set_finnhub_api_key(self, value: str) -> None:
        self._set_env("FINNHUB_API_KEY", value)

    def set_mistral_api_key(self, value: str) -> None:
        self._set_env("MISTRAL_API_KEY", value)

    def set_language(self, language: str) -> None:
        if language not in SUPPORTED_LANGUAGES:
            raise ValueError(f"Unsupported language: {language}")
        self._language = language
        self._set_env("APP_LANGUAGE", language)

    def set_theme(self, theme: str) -> None:
        if theme not in SUPPORTED_THEMES:
            raise ValueError(f"Unsupported theme: {theme}")
        self._theme = theme
        self._set_env("APP_THEME", theme)

    def has_required_keys(self) -> bool:
        return bool(self.finnhub_api_key) and bool(self.mistral_api_key)

    def _set_env(self, key: str, value: str) -> None:
        os.environ[key] = value
        try:
            set_key(str(ENV_PATH), key, value)
        except OSError as exc:
            logger.warning("Could not persist %s to .env: %s", key, exc)


settings = Settings()
