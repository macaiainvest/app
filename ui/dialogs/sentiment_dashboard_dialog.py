# MacaiaInvest - A financial analysis tool
# Copyright (C) 2026 MacaiaInvest
"""Historical view of sentiment analyses already saved locally."""

from __future__ import annotations

import re
from datetime import datetime, timezone

import pandas as pd
from PyQt6.QtWidgets import QDialog, QLabel, QTableWidget, QTableWidgetItem, QVBoxLayout

from config.translations.i18n import tr
from data.database import Database

_SOURCE_PATTERN = re.compile(r"^(?:Fonte notizie|News source|Source des actualités):\s*(.+?)(?:\s+—.*)?$", re.IGNORECASE)


class SentimentDashboardDialog(QDialog):
    """Shows saved sentiment history without requesting new data."""

    def __init__(self, database: Database, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle(tr("sentiment.dashboard.title"))
        self.resize(820, 420)
        layout = QVBoxLayout(self)
        self.status_label = QLabel()
        self.status_label.setWordWrap(True)
        layout.addWidget(self.status_label)
        self.table = QTableWidget(0, 5)
        self.table.setAlternatingRowColors(True)
        self.table.setHorizontalHeaderLabels(
            [
                tr("sentiment.dashboard.symbol"),
                tr("sentiment.dashboard.source"),
                tr("sentiment.dashboard.summary"),
                tr("sentiment.dashboard.updated"),
                tr("sentiment.dashboard.freshness"),
            ]
        )
        self.table.horizontalHeader().setStretchLastSection(True)
        layout.addWidget(self.table)
        self._load(database)

    def _load(self, database: Database) -> None:
        results = database.load_latest_analysis_results("sentiment")
        if results.empty:
            self.status_label.setText(tr("sentiment.dashboard.empty"))
            return

        history = results
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        self.table.setRowCount(len(history))
        stale_count = 0
        for row_index, record in enumerate(history.itertuples(index=False)):
            result = "" if pd.isna(record.result) else str(record.result)
            lines = [line.strip() for line in result.splitlines() if line.strip()]
            source_match = _SOURCE_PATTERN.match(lines[0]) if lines else None
            source = source_match.group(1) if source_match else tr("sentiment.dashboard.unspecified")
            summary_lines = lines[1:] if source_match else lines
            summary = summary_lines[0] if summary_lines else tr("sentiment.dashboard.no_summary")
            updated = pd.to_datetime(record.created_at, errors="coerce", utc=True)
            if pd.isna(updated):
                freshness = tr("sentiment.dashboard.unknown_age")
                updated_text = str(record.created_at or "—")
                stale = True
            else:
                updated_at = updated.to_pydatetime().astimezone(timezone.utc)
                age_seconds = max(0.0, (now - updated_at.replace(tzinfo=None)).total_seconds())
                age_days = int(age_seconds // 86_400)
                updated_text = updated_at.strftime("%Y-%m-%d %H:%M UTC")
                stale = age_seconds > 7 * 86_400
                freshness = tr(
                    "sentiment.dashboard.stale" if stale else "sentiment.dashboard.recent",
                    days=age_days,
                )
            stale_count += int(stale)
            values = [str(record.symbol), source, summary, updated_text, freshness]
            for column, value in enumerate(values):
                item = QTableWidgetItem(value)
                item.setToolTip(result)
                self.table.setItem(row_index, column, item)
        self.table.resizeColumnsToContents()
        self.status_label.setText(
            tr("sentiment.dashboard.count", count=len(history), stale=stale_count)
        )
