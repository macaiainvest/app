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
"""Verifica out-of-sample di Macaia Fusion e del rating tecnico sui dati reali.

Scarica lo storico aggiornato, poi "torna indietro nel tempo": per una serie di
date di taglio nell'ultimo anno esegue l'analisi SOLO con i dati disponibili a
quella data e confronta la decisione con il rendimento realizzato nei
``horizon`` giorni successivi. Nessun dato futuro entra nel modello.

Uso:
    python scripts/evaluate_fusion.py --symbols AAPL MSFT NVDA ENI.MI --horizons 5 10 20 --cuts 12
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from api.market_data_client import MarketDataClient  # noqa: E402
from models.meta_model import MacaiaFusionModel  # noqa: E402
from models.technical_analysis import rate_investment  # noqa: E402


def evaluate_symbol(df: pd.DataFrame, horizon: int, cuts: int, test_bars: int) -> list[dict]:
    n = len(df)
    first_cut = max(200, n - test_bars)
    cut_points = np.linspace(first_cut, n - horizon - 1, num=cuts, dtype=int)
    rows: list[dict] = []
    for t in sorted(set(cut_points)):
        history = df.iloc[: t + 1].reset_index(drop=True)
        realized = float(df["close"].iloc[t + horizon] / df["close"].iloc[t] - 1.0)
        started = time.perf_counter()
        report = MacaiaFusionModel(horizon_days=horizon).analyze(history)
        rating, _ = rate_investment(history, forecast_days=horizon)
        rows.append(
            {
                "date": df["date"].iloc[t],
                "decision": report.decision,
                "score": report.score,
                "expected_gain": report.expected_gain,
                "reliability": report.reliability,
                "rating": rating,
                "realized": realized,
                "seconds": time.perf_counter() - started,
            }
        )
    return rows


def summarize(symbol: str, horizon: int, rows: list[dict]) -> str:
    frame = pd.DataFrame(rows)
    decided = frame[frame["decision"] != "MANTIENI"]
    hits = ((decided["score"] > 0) == (decided["realized"] > 0)).sum() if not decided.empty else 0
    # Rating: >=3.5 e' un "compra", <=2.5 un "vendi"; il resto e' neutro.
    rated = frame[(frame["rating"] >= 3.5) | (frame["rating"] <= 2.5)]
    rating_hits = ((rated["rating"] >= 3.5) == (rated["realized"] > 0)).sum() if not rated.empty else 0
    # Rendimento medio della strategia: segno della decisione * rendimento realizzato.
    strat = float((np.sign(decided["score"]) * decided["realized"]).mean()) if not decided.empty else float("nan")
    gain_err = frame.dropna(subset=["expected_gain"])
    mae = float((gain_err["expected_gain"] - gain_err["realized"]).abs().mean()) if not gain_err.empty else float("nan")
    return (
        f"{symbol:8s} h={horizon:2d}  fusion: {hits}/{len(decided)} corrette su {len(frame)} tagli "
        f"(hit {hits / len(decided):.0%}, rend. medio per decisione {strat:+.2%}, MAE gain {mae:.2%})  |  "
        f"rating: {rating_hits}/{len(rated)} (hit {rating_hits / len(rated) if len(rated) else float('nan'):.0%})  "
        f"[{frame['seconds'].mean():.1f}s/analisi]"
        if len(decided)
        else f"{symbol:8s} h={horizon:2d}  fusion: nessuna decisione su {len(frame)} tagli  |  rating: {rating_hits}/{len(rated)}"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--symbols", nargs="+", default=["AAPL", "MSFT", "NVDA", "ENI.MI", "ISP.MI", "KO"])
    parser.add_argument("--horizons", nargs="+", type=int, default=[5, 10, 20])
    parser.add_argument("--cuts", type=int, default=12, help="date di taglio per simbolo/orizzonte")
    parser.add_argument("--test-bars", type=int, default=250, help="ampiezza (barre) del periodo di verifica finale")
    args = parser.parse_args()

    client = MarketDataClient()
    all_rows: list[tuple[str, int, list[dict]]] = []
    for symbol in args.symbols:
        try:
            df = client.get_historical_data(symbol, period="5y")
        except Exception as exc:  # noqa: BLE001
            print(f"{symbol}: download fallito ({exc})")
            continue
        print(f"{symbol}: {len(df)} barre, ultimo close {df['close'].iloc[-1]:.2f} del {df['date'].iloc[-1].date()}")
        for horizon in args.horizons:
            rows = evaluate_symbol(df, horizon, args.cuts, args.test_bars)
            all_rows.append((symbol, horizon, rows))
            print(summarize(symbol, horizon, rows), flush=True)

    total_dec = total_hit = 0
    total_rated = total_rating_hit = 0
    for _, _, rows in all_rows:
        frame = pd.DataFrame(rows)
        decided = frame[frame["decision"] != "MANTIENI"]
        total_dec += len(decided)
        total_hit += int(((decided["score"] > 0) == (decided["realized"] > 0)).sum())
        rated = frame[(frame["rating"] >= 3.5) | (frame["rating"] <= 2.5)]
        total_rated += len(rated)
        total_rating_hit += int(((rated["rating"] >= 3.5) == (rated["realized"] > 0)).sum())
    if total_dec:
        print(f"\nTOTALE fusion: {total_hit}/{total_dec} = {total_hit / total_dec:.1%}")
    if total_rated:
        print(f"TOTALE rating: {total_rating_hit}/{total_rated} = {total_rating_hit / total_rated:.1%}")


if __name__ == "__main__":
    main()
