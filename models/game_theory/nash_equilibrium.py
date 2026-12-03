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
"""Game-theoretic (Nash equilibrium) strategic analysis for market scenarios."""

from __future__ import annotations

import numpy as np
import nashpy as nash

from utils.logger import get_logger

logger = get_logger(__name__)


class NashEquilibriumAnalyzer:
    """Computes Nash equilibria for simple 2-player payoff matrices.

    Useful to model strategic interactions such as "hold vs sell" decisions
    between two market participants (e.g. retail vs institutional behaviour).
    """

    def __init__(self, payoff_a: np.ndarray, payoff_b: np.ndarray) -> None:
        self.payoff_a = np.array(payoff_a, dtype=float)
        self.payoff_b = np.array(payoff_b, dtype=float)
        self.game = nash.Game(self.payoff_a, self.payoff_b)

    def equilibria(self) -> list[tuple[np.ndarray, np.ndarray]]:
        """Return the list of Nash equilibria found via support enumeration."""
        return list(self.game.support_enumeration())

    @classmethod
    def buy_sell_scenario(cls, expected_gain: float, expected_loss: float) -> "NashEquilibriumAnalyzer":
        """Build a simple 2x2 buy/sell payoff matrix from expected gain/loss values."""
        payoff_a = np.array([[expected_gain, -expected_loss], [-expected_loss, 0]])
        payoff_b = np.array([[expected_gain, expected_loss], [expected_loss, 0]])
        return cls(payoff_a, payoff_b)
