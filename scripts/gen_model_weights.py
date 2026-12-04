"""把 reports/_probe/model_scoring.json 生成为代码常量。"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "reports" / "_probe" / "model_scoring.json"
DST = ROOT / "backend" / "modules" / "opportunities" / "scoring" / "model_weights.py"


def fmt_weights(d: dict) -> str:
    lines = []
    for k, v in d.items():
        lines.append(f'        "{k}": {v},')
    return "\n".join(lines)


def main() -> int:
    p = json.loads(SRC.read_text(encoding="utf-8"))
    out = [
        '"""模型评分权重与阈值（由 scripts/build_model_weights.py 自动生成，勿手改）。',
        "",
        "来源：2026-12-04 用 17,881 条回测样本按市场拟合（岭回归，alpha=1.0）。",
        "特征为 18 项指标得分，目标为缩尾后的 R 倍数；系数已换算到原始分数量纲。",
        '"""',
        "",
        "MODEL_WEIGHTS = {",
    ]
    for market, weights in p["weights"].items():
        out.append(f'    "{market}": {{')
        out.append(fmt_weights(weights))
        out.append("    },")
    out.append("}")
    out.append("")
    out.append("MODEL_INTERCEPT = {")
    for market, b in p["intercept"].items():
        out.append(f'    "{market}": {b},')
    out.append("}")
    out.append("")
    out.append("MODEL_GRADE_THRESHOLDS = {")
    for market, pools in p["thresholds"].items():
        out.append(f'    "{market}": {{')
        for pool, t in pools.items():
            vals = ", ".join(f'"{k}": {v}' for k, v in t.items())
            out.append(f'        "{pool}": {{{vals}}},')
        out.append("    },")
    out.append("}")
    out.append("")

    DST.write_text("\n".join(out), encoding="utf-8")
    print(f"written: {DST}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
