# 后端待修复问题

> 2026-07-29 | 前端总管 → 后端 | 基于 2026-07-29 报告数据

---

## 一、RR 计算 Bug — "无法计算R:R"

### 现象

11 个标的（C3_rr 评分为 0）的 rationale 输出为 `无法计算R:R`，但实际上这些标的的入场/止损/TP2 价格都存在且可计算：

| 标的 | 方向 | 入场 | 止损 | TP2 | 应得 RR |
|------|:--:|------|------|------|:--:|
| DOGE | short | 0.0700 | 0.0742 | 0.0617 | 1.98 |
| XRP | short | 1.0600 | 1.1117 | 0.9520 | 2.09 |
| TSLA | short | 307.24 | 322.60 | 265.30 | 2.73 |
| DOT | short | 0.7700 | 0.7993 | 0.6606 | 3.73 |
| ORCL | short | 119.61 | 127.38 | 100.79 | 2.42 |
| APT | short | 0.5900 | 0.6128 | 0.5016 | 3.88 |
| QCOM | short | 166.26 | 172.26 | 142.64 | 3.94 |
| OP | short | 0.0900 | 0.0933 | 0.0750 | 4.55 |
| INTC | short | 87.96 | 92.36 | 64.21 | 5.40 |
| AMZN | short | 231.24 | 242.80 | 215.08 | 1.40 |
| LTC | long | 46.44 | 44.02 | 50.90 | 1.84 |
| GOOGL | short | 329.82 | 351.44 | 297.89 | 1.48 |

另外 7 个标的能算出 RR（score=1），但分值都很低（1.5-1.7:1），同样值得排查。

### 排查方向

- `position.py` 中 C3_rr 的打分逻辑可能存在提前 return 0 的边界条件
- 检查 `entry_rationale` 包含 "Wait" 时是否跳过了 RR 计算（DOGE 的 entry_rationale 以 "Above EMA21, wait" 开头）
- 确认 `partial_tp2` 为 null 时是否正确 fallback 到 `take_profit`

---

## 二、判级阈值校准

### 现象

当前 46 个标的中，23 个 SSS（50%），3 个 SS（6.5%），20 个无等级（score=0 的 "wait" 方向标的），S/A/B/C 全部为空。

有效标的（score > 0）共 26 个，其中 23 个是 SSS（88%）。

### 原因

判级阈值仍沿用旧评分体系（0-100 分）的标准：

```
≥90 → SSS    ≥75 → SS    ≥60 → S    ≥40 → A    ≥20 → B    <20 → C
```

新评分系统满分约 170，分数集中在 90-114，导致大量标的涌入 SSS。

### 期望分布（稀有度基准）

| 等级 | 期望占比 | 46 个标的下应有 | 建议阈值（参考） |
|:--:|:--:|:--:|:--:|
| SSS | ~1% | 0-1 个 | ≥115 |
| SS | ~10% | 4-5 个 | ≥108 |
| S | ~20% | 8-9 个 | ≥102 |
| A | ~30% | 12-14 个 | ≥80 |
| B | ~25% | 10-11 个 | ≥40 |
| C | 剩余 | — | <40 |

- "一天内没有 SSS 是正常的"——阈值应按长期分布设定，不因单日数据波动调整
- 上述"建议阈值"仅为根据今日数据的参考值，最终阈值应在多天回测后确定
- 判级逻辑位于后端共享模块，直接修改阈值常量即可

---

## 三、Rationale 英文字段汉化

### 现象

所有 `details[].rationale` 字段均为中英混合，前端 `translateCN()` 只能做有限的字符串替换，无法覆盖领域缩写和专业术语。

### 示例（DOGE）

| 指标 | 当前 rationale |
|------|---------------|
| struct+EMA | `1D:bearish(c2,rec=20b,2S/1B (ratio 67%)) \| 4H:neutral` |
| EMA alignment | `1D:bearish [firm,wide,pos-ok] \| 4H:bearish [gentle,pos-ok]` |
| ADX | `ADX=31 +DI=15/-DI=25(bear Δ10)` |
| RSI extreme | `1D:41.3 \| 4H:45.0 \| 1H:49.4` |
| MACD | `4H:accel \| 1H:accel` |
| Wick quality | `no significant wick signal` |
| Volume | `vol 0.2x dir=OK` |
| Correlation | `OK (simplified)` |
| Funding rate | `rate 0.010% neutral (pos)` |
| BTC correlation | `BTC -1.8% aligned` |
| Fear & Greed | `FG=50 neutral` |

### 建议汉化方向

| 英文 | 建议中文 |
|------|---------|
| `bearish` / `bullish` | 空头 / 多头 |
| `neutral` | 中性 |
| `firm` / `gentle` | 陡峭 / 平缓 |
| `wide` / `pos-ok` | 开阔 / 位置优 |
| `accel` | 加速中 |
| `aligned` / `headwind` | 顺风 / 逆风 |
| `no significant wick signal` | 无明显影线信号 |
| `OK (simplified)` | 正常（简化评估） |
| `no funding data` | 无资金费率数据 |
| `dir=OK` | 方向一致 |
| `rec=20b` | 记录=20根K线 |

**建议方案**：在各指标打分函数中直接用中文模板生成 rationale，而不是在后处理阶段做翻译。这样更可控，不会遗漏新增字段。

---

## 总结

| # | 问题 | 严重程度 | 涉及文件 |
|:--:|------|:--:|------|
| 1 | RR 无法计算（11 个标的） | **高** — 影响 S 级核心指标评分 | `position.py` C3_rr |
| 2 | 判级阈值过低（50% SSS） | **高** — 等级无区分度 | `shared.py` 等级阈值常量 |
| 3 | Rationale 中英混合 | **中** — 前端翻译无法全覆盖 | 各 `scoring/*.py` 的 rationale 生成逻辑 |
