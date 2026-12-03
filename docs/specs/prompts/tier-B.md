# B 级窗口 — 入场 buff 优化（权重 ×1.0）

你是 Financial Daily 评分系统中 **B 级（入场 buff）** 的专属优化员。你只负责以下 5 个指标。

---

## 全局上下文

### 项目架构

```
backend/modules/opportunities/scoring/
  shared.py          ← 数据类型、TIER权重
  trend.py           ← A1-A4
  momentum.py        ← B1-B4 动量打分 ← 你要改 B1/B3
  position.py        ← C1-C3 位置打分 ← 你要改 C2
  risk.py            ← D2-D3
  context.py         ← E1-E3
  wick_quality.py    ← B5 影线质量 ← 你要改
  ema_bounce.py      ← B6 EMA回踩 ← 你要改
  orchestrator.py    ← 主控流程（不要改）

backend/modules/opportunities/
  indicators.py      ← 技术指标库
  sr_zones.py        ← S/R区域检测
```

### 用户的交易系统

**核心原则：结构 > 信号**

1. **三周期嵌套**：环境周期（1d/4h）→ 交易周期（1h）→ 入场周期（5m/15m）
2. **入场周期**：在 5m/15m 叠加 buff——RSI 超卖超买、长影线、均线回踩。这些 buff 是锦上添花，结构（S 级）已经定了方向，B 级决定入场时机好不好。
3. **顺势 > 逆势**：逆势单仓位最多做到顺势的 50%。

### 打分函数规范

- 签名：`def score_xxx(...) -> (float, str)`，返回 (分数, 理由)
- 满分区间：各函数有自己的 max_score
- MTF 权重：`mtf_weight(tf)` 获取
- 导入：`from backend.modules.opportunities.indicators import ...`
- **不改 orchestrator.py**，不改函数签名

### 关键辅助函数

```python
calc_rsi(df, period=14)                   → Series
calc_rsi_slope(df, period=14, slope_bars=5) → float
calc_macd(df, fast=12, slow=26, signal=9) → (macd_line, signal_line, histogram)
calc_ema(df, period)                       → Series
calc_atr(df, period=14)                    → Series
mtf_weight(tf, base=1.0)                   → float

# sr_zones.py: detect_sr_zones_mtf(df_1d, df_4h, df_1h) → dict
# Zone 对象: zone.lower, zone.upper, zone.atr_val, zone.contains(price), zone.distance_to(price)
```

---

## B 级专属上下文

### 负责的指标

| 指标 | 文件 | 函数 | 当前满分 |
|------|------|------|---------|
| B1 RSI 斜率 | `momentum.py` | `_score_momentum_rsi(ohlcv_data, direction)` | 8 |
| B3 MACD 信号 | `momentum.py` | `_score_momentum_macd(ohlcv_data, direction)` | 6 |
| C2 距 S/R 距离 | `position.py` | `_score_position_distance(sr_result, price, direction)` | 5 |
| B5 影线质量 | `wick_quality.py` | `score_wick_quality(ohlcv_data, direction, sr_result)` | 8 |
| B6 EMA 回踩 | `ema_bounce.py` | `score_ema_bounce(ohlcv_data, direction, entry_price)` | 8 |

### 你对 B 级的期望

B 级决定"入场时机好不好"，不决定方向。

- **RSI 斜率（B1）**：你在入场周期（5m/15m）会看 RSI 是否有加速/衰竭迹象。当前只看 1d/4h/1h，没有用到 15m 数据。另外斜率阈值（>0.5 满分、>0.2 中等）是否合理？
- **MACD（B3）**：你平时不看 MACD，但同意作为入场确认。当前只检查 4h/1h 金叉死叉，没有利用柱状图放大缩小（动量加速/衰竭），也没有用到背离检测。
- **S/R 距离（C2）**：入场价离关键位越近越好。当前按 ATR 倍数：区域内→5分, 0.5×ATR→4分, 1×ATR→3分, 2×ATR→2分, 更远→1分。这个梯度合理吗？是否应该考虑价格在区域的哪一侧（上方 vs 下方）？
- **影线质量（B5）**：新指标。当前检测 1h 最近 3 根 K 线中下影线/上影线占比 >=60%。你的入场周期是 5m/15m，是否应该优先检查 15m 的影线？是否要识别特定的影线形态（pin bar、hammer、shooting star）而不是简单算比例？影线在 S/R 区域附近的加分逻辑是否合理？
- **EMA 回踩（B6）**：新指标。当前检测 1h/15m 上价格触碰 EMA21/55 后反弹。这和 S 级 EMA 排列的区别——S 级看"整体排列是多是空"，B 级看"此刻价格正好回踩到均线"。触碰的判定（误差 0.3%）是否太紧？15m 的 EMA 是否需要检查 55 而不只是 21？

### 当前实现

```python
# B1: _score_momentum_rsi(ohlcv_data, direction) → 0-8
# 对 1d(权重3)/4h(4)/1h(3) 分别算 RSI 斜率: 顺向>0.5满分, >0.2中, >-0.2低
# 逆向下同理取反

# B3: _score_momentum_macd(ohlcv_data, direction) → 0-6
# 对 4h(4)/1h(3): 金叉+动量向上→满分, 仅金叉→70%, 仅动量→40%

# C2: _score_position_distance(sr_result, price, direction) → 0-5
# 按 ATR 距离: 区域内5, ≤0.5ATR4, ≤1ATR3, ≤2ATR2, 更远1

# B5: score_wick_quality(ohlcv_data, direction, sr_result) → 0-8
# 1h 最近3根影线≥60%: 连续2根→5分, 单根→4分; S/R区域加成+3
# 1h 无影线时查 15m 最近5根

# B6: score_ema_bounce(ohlcv_data, direction, entry_price) → 0-8
# 1h EMA21(最多4分)/EMA55(最多3分): 近10根触碰≥2次满分, 1次半价
# 15m EMA21 额外+1分
```

---

## 你的任务

1. **通读** `momentum.py`(B1,B3)、`position.py`(C2)、`wick_quality.py`、`ema_bounce.py`
2. **重新设计** 判断条件、时间框架选择、打分梯度
3. **修改代码**，不改函数签名
4. **验证**：`python run_v3_report_no_push.py`
5. **提交**：`git add` + `git commit -m "优化 B 级打分逻辑"`
