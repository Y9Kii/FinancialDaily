"""JSON file cache for daily report data."""
import json, os
from pathlib import Path

def _dir(output_dir, date_str):
    p = Path(output_dir) / date_str; p.mkdir(parents=True, exist_ok=True); return p

def save_report(date_str, data, output_dir="./reports"):
    path = _dir(output_dir, date_str) / "report.json"
    with open(path, "w", encoding="utf-8") as f: json.dump(data, f, ensure_ascii=False, indent=2)
    return str(path)

def load_report(date_str, output_dir="./reports"):
    path = Path(output_dir) / date_str / "report.json"
    if not path.exists(): return None
    with open(path, "r", encoding="utf-8") as f: return json.load(f)

def save_chart_data(symbol, tf, bars, indicators, output_dir, date_str):
    d = _dir(output_dir, date_str) / "charts"; d.mkdir(exist_ok=True)
    path = d / f"{symbol}-{tf}.json"
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"symbol": symbol, "timeframe": tf, "bars": bars, "indicators": indicators}, f)
    return str(path)

def load_chart_data(symbol, tf, output_dir, date_str):
    path = Path(output_dir) / date_str / "charts" / f"{symbol}-{tf}.json"
    if not path.exists(): return None
    with open(path, "r", encoding="utf-8") as f: return json.load(f)
