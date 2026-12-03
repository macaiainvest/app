# MacaiaInvest - A financial analysis tool
# Copyright (C) 2026 MacaiaInvest
"""Dialog for running a walk-forward technical backtest."""

from __future__ import annotations

from PyQt6.QtWidgets import (
    QDialog,
    QDoubleSpinBox,
    QFormLayout,
    QHBoxLayout,
    QPushButton,
    QSpinBox,
    QTextEdit,
    QVBoxLayout,
)


class BacktestDialog(QDialog):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Backtest walk-forward")
        self.resize(520, 420)
        layout = QVBoxLayout(self)
        form = QFormLayout()
        self.horizon_spin = QSpinBox()
        self.horizon_spin.setRange(5, 120)
        self.horizon_spin.setValue(10)
        form.addRow("Orizzonte decisione:", self.horizon_spin)
        self.step_spin = QSpinBox()
        self.step_spin.setRange(10, 120)
        self.step_spin.setValue(10)
        form.addRow("Passo (giorni):", self.step_spin)
        self.horizon_spin.valueChanged.connect(self._sync_step_range)
        self.transaction_cost_spin = QDoubleSpinBox()
        self.transaction_cost_spin.setRange(0.0, 100.0)
        self.transaction_cost_spin.setDecimals(1)
        self.transaction_cost_spin.setSuffix(" bps per lato")
        self.transaction_cost_spin.setValue(0.0)
        form.addRow("Costo di transazione:", self.transaction_cost_spin)
        layout.addLayout(form)
        self.output = QTextEdit()
        self.output.setReadOnly(True)
        layout.addWidget(self.output)
        buttons = QHBoxLayout()
        self.run_button = QPushButton("Esegui backtest")
        buttons.addWidget(self.run_button)
        close_button = QPushButton("Chiudi")
        close_button.clicked.connect(self.reject)
        buttons.addWidget(close_button)
        layout.addLayout(buttons)

    def selected_horizon(self) -> int:
        return self.horizon_spin.value()

    def selected_step(self) -> int:
        return self.step_spin.value()

    def selected_transaction_cost_bps(self) -> float:
        return self.transaction_cost_spin.value()

    def _sync_step_range(self, horizon: int) -> None:
        self.step_spin.setMinimum(horizon)
        if self.step_spin.value() < horizon:
            self.step_spin.setValue(horizon)

    def show_result(self, text: str) -> None:
        self.output.setPlainText(text)
