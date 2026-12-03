# MacaiaInvest - A financial analysis tool
# Copyright (C) 2026 MacaiaInvest
"""Dialog for configuring market stress-scenario simulations."""

from __future__ import annotations

from PyQt6.QtWidgets import (
    QComboBox,
    QDialog,
    QDoubleSpinBox,
    QFormLayout,
    QHBoxLayout,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
)

from models.simulation.scenario_analysis import SCENARIOS


class SimulationDialog(QDialog):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Simulazione di scenario")
        self.setMinimumWidth(420)

        layout = QVBoxLayout(self)
        form = QFormLayout()

        self.scenario_combo = QComboBox()
        self.scenario_combo.addItems(list(SCENARIOS))
        form.addRow("Scenario:", self.scenario_combo)

        self.horizon_spin = QSpinBox()
        self.horizon_spin.setRange(5, 365)
        self.horizon_spin.setValue(63)
        form.addRow("Orizzonte (giorni):", self.horizon_spin)

        self.simulations_spin = QSpinBox()
        self.simulations_spin.setRange(100, 20000)
        self.simulations_spin.setSingleStep(100)
        self.simulations_spin.setValue(2000)
        form.addRow("Simulazioni:", self.simulations_spin)

        self.drift_shift_spin = QDoubleSpinBox()
        self.drift_shift_spin.setRange(-0.05, 0.05)
        self.drift_shift_spin.setDecimals(4)
        self.drift_shift_spin.setSingleStep(0.0005)
        form.addRow("Variazione deriva giornaliera:", self.drift_shift_spin)

        self.volatility_spin = QDoubleSpinBox()
        self.volatility_spin.setRange(0.25, 5.0)
        self.volatility_spin.setDecimals(2)
        self.volatility_spin.setSingleStep(0.25)
        self.volatility_spin.setValue(1.0)
        form.addRow("Moltiplicatore volatilità:", self.volatility_spin)

        layout.addLayout(form)
        buttons = QHBoxLayout()
        run_button = QPushButton("Esegui")
        run_button.clicked.connect(self.accept)
        buttons.addWidget(run_button)
        layout.addLayout(buttons)
        self.scenario_combo.currentTextChanged.connect(self._apply_preset)

    def _apply_preset(self, name: str) -> None:
        preset = SCENARIOS[name]
        self.drift_shift_spin.setValue(preset["drift_shift"])
        self.volatility_spin.setValue(preset["volatility_multiplier"])

    def selected_scenario(self) -> str:
        return self.scenario_combo.currentText()

    def selected_horizon(self) -> int:
        return self.horizon_spin.value()

    def selected_simulations(self) -> int:
        return self.simulations_spin.value()

    def selected_drift_shift(self) -> float:
        return self.drift_shift_spin.value()

    def selected_volatility_multiplier(self) -> float:
        return self.volatility_spin.value()
