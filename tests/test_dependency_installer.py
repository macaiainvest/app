"""Tests for dependency version and import checks."""

from __future__ import annotations

import unittest
from unittest.mock import patch

from utils.dependency_installer import Requirement, is_installed


class IsInstalledTests(unittest.TestCase):
    @patch("utils.dependency_installer.importlib.metadata.version", return_value="1.2.3")
    @patch("utils.dependency_installer.__import__", create=True)
    def test_is_installed_accepts_the_pinned_version(self, mock_import, _mock_version) -> None:
        self.assertTrue(is_installed(Requirement(name="sample-package", version="1.2.3")))
        mock_import.assert_called_once_with("sample_package")

    @patch("utils.dependency_installer.importlib.metadata.version", return_value="1.2.2")
    @patch("utils.dependency_installer.__import__", create=True)
    def test_is_installed_rejects_a_different_version(self, mock_import, _mock_version) -> None:
        self.assertFalse(is_installed(Requirement(name="sample-package", version="1.2.3")))
        mock_import.assert_not_called()

    @patch("utils.dependency_installer.importlib.metadata.version", return_value="1.2.3")
    @patch("utils.dependency_installer.__import__", create=True, side_effect=ImportError)
    def test_is_installed_rejects_incomplete_installation(self, _mock_import, _mock_version) -> None:
        self.assertFalse(is_installed(Requirement(name="sample-package", version="1.2.3")))
