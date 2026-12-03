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
"""Matplotlib chart widgets embedded into the Qt UI via FigureCanvasQTAgg."""

from __future__ import annotations

import pandas as pd
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg, NavigationToolbar2QT
from matplotlib.figure import Figure


class ChartCanvas(FigureCanvasQTAgg):
    """A Matplotlib canvas embeddable as a Qt widget for financial charts.

    Supports Yahoo-Finance-style interaction: mouse wheel zooms in/out around
    the cursor position, and (combined with `create_toolbar`) drag-to-pan and
    rectangle-zoom are available via the standard Matplotlib navigation bar.
    """

    def __init__(self, parent=None, width: float = 6, height: float = 4, dpi: int = 100) -> None:
        self.figure = Figure(figsize=(width, height), dpi=dpi)
        self.figure.patch.set_facecolor("#ffffff")
        super().__init__(self.figure)
        self.setParent(parent)
        self.axes = self.figure.add_subplot(111)
        self.axes.set_facecolor("#ffffff")
        self.axes.spines["top"].set_visible(False)
        self.axes.spines["right"].set_visible(False)
        self.axes.spines["left"].set_color("#dfe5ee")
        self.axes.spines["bottom"].set_color("#dfe5ee")
        self.axes.tick_params(colors="#667085")
        self._dark_theme = False
        self.mpl_connect("scroll_event", self._on_scroll)

    def create_toolbar(self, parent=None) -> NavigationToolbar2QT:
        """Return a standard Matplotlib toolbar (pan, box-zoom, reset, save) for this canvas."""
        return NavigationToolbar2QT(self, parent)

    def _on_scroll(self, event) -> None:
        """Zoom in/out around the cursor position, like Yahoo Finance's chart."""
        if event.xdata is None or event.inaxes is None:
            return
        scale = 0.85 if event.button == "up" else 1 / 0.85
        xlim = self.axes.get_xlim()
        xdata = event.xdata
        new_left = xdata - (xdata - xlim[0]) * scale
        new_right = xdata + (xlim[1] - xdata) * scale
        self.axes.set_xlim(new_left, new_right)
        self.draw_idle()

    def clear(self) -> None:
        self.axes.clear()
        self._style_axes()
        self.draw()

    def set_theme(self, theme: str) -> None:
        if theme not in ("light", "dark"):
            raise ValueError(f"Unsupported theme: {theme}")
        self._dark_theme = theme == "dark"
        self._style_axes()
        self.draw_idle()

    def _style_axes(self) -> None:
        background = "#171b22" if self._dark_theme else "#ffffff"
        foreground = "#e4e7ec" if self._dark_theme else "#172033"
        grid = "#475467" if self._dark_theme else "#dfe5ee"
        self.figure.patch.set_facecolor(background)
        self.axes.set_facecolor(background)
        self.axes.title.set_color(foreground)
        self.axes.xaxis.label.set_color(foreground)
        self.axes.yaxis.label.set_color(foreground)
        self.axes.tick_params(colors="#cbd5e1" if self._dark_theme else "#667085")
        for spine in self.axes.spines.values():
            spine.set_color(grid)
        legend = self.axes.get_legend()
        if legend:
            legend.get_frame().set_facecolor("#202630" if self._dark_theme else "#ffffff")
            legend.get_frame().set_edgecolor(grid)
            for label in legend.get_texts():
                label.set_color(foreground)

    def _draw_technical_overlay(self, df: pd.DataFrame) -> None:
        """Overlay a light grid plus mobile (rolling) trend, moving average and
        support/resistance lines.

        Everything here is computed on a rolling window so the lines move
        forward with the price instead of being fixed for the whole chart
        history: a single straight regression (or a flat level) drawn across
        years of data is misleading once the trend changes direction.
        """
        from models.technical_analysis import compute_moving_average, compute_rolling_channel, compute_rolling_trend

        self.axes.grid(True, which="major", linestyle="--", linewidth=0.5, alpha=0.25)
        if len(df) < 2:
            return
        trend = compute_rolling_trend(df)
        self.axes.plot(df["date"], trend.values, color="#9e9e9e", linestyle=":", linewidth=1.2, label="Trend mobile")
        ma = compute_moving_average(df)
        self.axes.plot(df["date"], ma, color="#1565c0", linestyle="-", linewidth=1, alpha=0.8, label="Media mobile")
        channel = compute_rolling_channel(df)
        self.axes.plot(
            df["date"], channel.support_line, color="#2e7d32", linestyle="--", linewidth=1, alpha=0.7,
            label=f"Supporto mobile {channel.support_line[-1]:.2f}",
        )
        self.axes.plot(
            df["date"], channel.resistance_line, color="#c62828", linestyle="--", linewidth=1, alpha=0.7,
            label=f"Resistenza mobile {channel.resistance_line[-1]:.2f}",
        )

    def plot_historical(self, df: pd.DataFrame, symbol: str) -> None:
        """Plot the historical close price series for a symbol, with technical overlays."""
        self.axes.clear()
        self.axes.plot(df["date"], df["close"], label=f"{symbol} - Close", color="#0d47a1")
        self._draw_technical_overlay(df)
        self.axes.set_title(f"Andamento storico - {symbol}")
        self.axes.set_xlabel("Data")
        self.axes.set_ylabel("Prezzo")
        self.axes.legend(fontsize="small")
        self._style_axes()
        self.figure.autofmt_xdate()
        self.draw()

    def plot_forecast(self, historical_df: pd.DataFrame, forecast_df: pd.DataFrame, symbol: str) -> None:
        """Plot historical data together with a forecasted continuation and technical overlays."""
        self.axes.clear()
        self.axes.plot(historical_df["date"], historical_df["close"], label="Storico", color="#0d47a1")
        self._draw_technical_overlay(historical_df)
        self.axes.plot(forecast_df["date"], forecast_df["forecast"], label="Previsione", color="#ff6f00", linestyle="--")
        if "lower" in forecast_df.columns and "upper" in forecast_df.columns:
            self.axes.fill_between(
                forecast_df["date"], forecast_df["lower"], forecast_df["upper"], color="#ff6f00", alpha=0.2
            )
        self.axes.set_title(f"Previsione - {symbol}")
        self.axes.set_xlabel("Data")
        self.axes.set_ylabel("Prezzo")
        self.axes.legend(fontsize="small")
        self._style_axes()
        self.figure.autofmt_xdate()
        self.draw()

    def plot_comparison(self, series: dict[str, pd.DataFrame]) -> None:
        """Plot a normalized comparison (base 100) of multiple assets."""
        self.axes.clear()
        for symbol, df in series.items():
            normalized = df["close"] / df["close"].iloc[0] * 100
            self.axes.plot(df["date"], normalized, label=symbol)
        self.axes.set_title("Confronto asset (base 100)")
        self.axes.set_xlabel("Data")
        self.axes.set_ylabel("Valore normalizzato")
        self.axes.legend()
        self._style_axes()
        self.figure.autofmt_xdate()
        self.draw()

    def plot_scenarios(self, dates: pd.DatetimeIndex, scenario: object, symbol: str) -> None:
        """Plot a Monte Carlo scenario fan chart."""
        self.axes.clear()
        self.axes.plot(dates, scenario.lower_path, color="#78909c", linewidth=1, linestyle="--", label="Percentile 5%")
        self.axes.plot(dates, scenario.median_path, color="#1565c0", linewidth=2, label="Mediana")
        self.axes.plot(dates, scenario.upper_path, color="#78909c", linewidth=1, linestyle="--", label="Percentile 95%")
        self.axes.fill_between(dates, scenario.lower_path, scenario.upper_path, color="#90caf9", alpha=0.25)
        for path in scenario.paths.T[:: max(1, scenario.paths.shape[1] // 40)]:
            self.axes.plot(dates, path, color="#90a4ae", linewidth=0.35, alpha=0.12)
        self.axes.set_title(f"Simulazione scenario - {scenario.name} - {symbol}")
        self.axes.set_xlabel("Data")
        self.axes.set_ylabel("Prezzo")
        self.axes.legend(fontsize="small")
        self._style_axes()
        self.figure.autofmt_xdate()
        self.draw()

    def save(self, path: str) -> None:
        self.figure.savefig(path)
