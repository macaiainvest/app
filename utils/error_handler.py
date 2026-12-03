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
"""Centralized error handling so unexpected exceptions never crash the app.

Provides:
- ``safe_slot``: decorator for Qt slot methods (button clicks, menu actions),
  catching any exception, logging it and showing a critical message box.
- ``install_global_exception_handler``: a ``sys.excepthook`` replacement that
  catches anything that slips past slots (e.g. during widget construction).
"""

from __future__ import annotations

import functools
import sys
from typing import Callable, TypeVar

from utils.logger import get_logger

logger = get_logger(__name__)

F = TypeVar("F", bound=Callable)


def _show_error_dialog(parent, message: str) -> None:
    try:
        from PyQt6.QtWidgets import QApplication, QMessageBox

        if QApplication.instance() is None:
            return
        QMessageBox.critical(parent, "MacaiaInvest", message)
    except Exception:  # noqa: BLE001 - the error handler itself must never crash the app
        logger.exception("Impossibile mostrare la finestra di errore")


def safe_slot(func: F) -> F:
    """Wrap a Qt slot method so that any exception is logged and shown to the
    user via a message box instead of propagating and crashing the app.

    Qt connects ``clicked`` (and similar) signals by inspecting the slot's
    signature and forwards the signal's own arguments (e.g. the ``checked``
    bool) when the slot accepts them. Because this decorator wraps the
    original zero-argument method in ``*args, **kwargs``, Qt sees a
    variadic signature and forwards that extra argument, causing a
    ``TypeError`` for every plain, argument-less action method. Dropping any
    positional/keyword arguments coming from the signal keeps the wrapped
    method's real signature intact.
    """

    @functools.wraps(func)
    def wrapper(self, *args, **kwargs):
        try:
            return func(self)
        except Exception as exc:  # noqa: BLE001 - last-resort safety net for UI slots
            logger.exception("Errore non gestito in %s", func.__qualname__)
            _show_error_dialog(self, f"Si è verificato un errore imprevisto:\n\n{exc}\n\nDettagli nel file di log.")
            return None

    return wrapper  # type: ignore[return-value]


def install_global_exception_handler() -> None:
    """Install a process-wide excepthook that logs and reports uncaught exceptions."""

    def handle_exception(exc_type, exc_value, exc_traceback) -> None:
        if issubclass(exc_type, KeyboardInterrupt):
            sys.__excepthook__(exc_type, exc_value, exc_traceback)
            return

        logger.critical("Eccezione non gestita", exc_info=(exc_type, exc_value, exc_traceback))
        _show_error_dialog(None, f"Errore imprevisto:\n\n{exc_value}\n\nConsultare il file di log per i dettagli.")

    sys.excepthook = handle_exception
