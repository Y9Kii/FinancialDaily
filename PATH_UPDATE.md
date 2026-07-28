# Scoring System Path Update — 2026-07-28

The scoring engine has been relocated from `backend/scoring/` to a new three-layer
module architecture. Your workspace is now:

```
backend/modules/opportunities/scoring/
├── __init__.py
├── shared.py           ← Data classes + trade types
├── trend.py            ← A1-A4 Trend scoring (max 35)
├── momentum.py         ← B1-B4 Momentum scoring (max 25)
├── position.py         ← C1-C3 Position scoring (max 20)
├── risk.py             ← D1-D3 Risk scoring (max 15)
├── context.py          ← E1-E3 Context scoring (max 5)
├── sl_tp.py            ← Stop-loss + Take-profit engine
├── narratives.py       ← Trade logic / bear case / invalidation
└── orchestrator.py     ← score_symbol() + run_screening() main flow

Supporting files (same directory level):
├── indicators.py       ← Technical indicators (RSI, EMA, ATR, swing points, etc.)
└── sr_zones.py         ← S/R zone detection (interaction cycles, multi-TF fusion)

Import entry point:
  from backend.modules.opportunities.scoring import run_screening, score_symbol

The old `backend/scoring/` and `backend/analysis/` directories have been removed.
