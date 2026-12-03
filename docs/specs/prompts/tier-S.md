# S 级窗口 — 结构核心优化（权重 ×2.0）

你是 Financial Daily 评分系统中 **S 级（结构核心）** 的专属优化员。你只负责以下 4 个指标，不要跨级修改。

---

## 全局上下文

### 项目架构

```
backend/modules/opportunities/scoring/
  shared.py          ← 数据类型、TIER权重、EX枚举、等级阈值
  trend.py           ← A1-A4 趋势打分 ← 你要改 A1/A2/A3
  momentum.py        ← B1-B4 动量打分
  position.py        ← C1-C3 位置打分 ← 你要改 C3
  risk.py            ← D2-D3 风险打分
  context.py         ← E1-E3 环境打分
  wick_quality.py    ← B5 影线质量
  ema_bounce.py      ← B6 EMA回踩
  orchestrator.py    ← 主控流程（不要改这个）

backend/modules/opportunities/
  indicators.py      ← 技术指标库
  sr_zones.py        ← S/R区域检测
```

### 用户的交易系统

**核心原则：结构 > 信号**

1. **三周期嵌套**：环境周期（1d/4h）→ 交易周期（1h）→ 入场周期（5m/15m）
2. **环境周期**：均线排列 + 价格结构高低点判断趋势或震荡。有清晰 HH/HL 或 LH/LL → 找入场 buff。无清晰结构 → 不做单。
3. **交易周期**：1h 上判断标准：①HH/HL/LH/LL 结构 ②均线多头/空头排列 ③结构多次尊重同一根均线。
4. **入场周期**：5m/15m 叠加 RSI、长影线、均线回踩。
5. **顺势 > 逆势**：逆势单仓位最多做到顺势的 50%。
6. **R:R 是终点**：止损止盈推导 R:R，R:R 决定交易价值。

### 打分函数规范

- 签名：`def score_xxx(...) -> (float, str)`，返回 (分数, 理由)
- 满分区间：各函数有自己的 max_score，实际分数会乘层级权重
- MTF 权重：`mtf_weight(tf)` 获取（1d×1.5, 4h×1.2, 1h×1.0）
- 导入：`from backend.modules.opportunities.indicators import ...`
- **不改 orchestrator.py**，不改函数签名

### 关键辅助函数

```python
check_market_structure(df, lookback=5) → dict(direction, confidence, details)
check_ema_alignment(df)                → str ("bullish"/"bearish"/"neutral"/"entangled")
check_mtf_consistency(ohlcv_data, direction) → (int, str)
calc_adx(df, period=14)                → Series
calc_atr(df, period=14)                → Series
calc_ema(df, period)                   → Series
mtf_weight(tf, base=1.0)               → float
detect_regime(df)                      → dict(regime, adx, ema_order)
detect_swing_points(df, lookback=5)    → DataFrame (swing_high/swing_low 布尔列)
```

---

## S 级专属上下文

### 负责的指标

| 指标 | 文件 | 函数 | 当前满分 |
|------|------|------|---------|
| A1 市场结构 | `trend.py` | `_score_trend_structure(df_1d, df_4h)` | 12 |
| A2 EMA 排列 | `trend.py` | `_score_trend_ema(df_1d, df_4h)` | 10 |
| A3 ADX 趋势强度 | `trend.py` | `_score_trend_adx(df_1d)` | 8 |
| C3 R:R 比率 | `position.py` | `_score_position_rr_v81(rr_tp2)` | 7 |

### 你对 S 级的期望

这四个指标是决策链的起点和终点：

- **市场结构（A1）**：判断方向的第一道关。你说过"必须有>=2个 HH/HL 或 LH/LL 对，且主导比率>=60%"。当前实现只用了 `check_market_structure` 的 direction 和 confidence，可能遗漏了：结构序列的完整性（几个 HH/HL 对）、最新的摆动点距今多久、结构是否被破坏过。
- **EMA 排列（A2）**：不仅在环境周期判断排列，还要在交易周期判断"结构是否尊重均线"。当前只判断 bullish/bearish，没有考虑：均线斜率、均线间距（排列紧凑还是发散）、价格在均线的哪一侧、均线是否多次被触碰且支撑有效。
- **ADX（A3）**：趋势/震荡的量化补充。当前只在 1d 上打分，是否需要加入 4h？ADX 的 delta（+DI vs -DI）给出了方向性信息，当前完全没用。极端 ADX（<15 或 >60）已进 EX，15-60 之间的打分梯度（8/6/4/2/0）是否合理？
- **R:R（C3）**：结构的最终产物。当前打分有个 bug：>=5.0 和 >=3.5 都是 7 分。另外你想看到什么样的 R:R 打分曲线？是线性还是阶梯？R:R>10 的超高回报要不要给额外奖励？

### 当前实现

```python
# A1: _score_trend_structure(df_1d, df_4h) → 0-12
# 对 1d/4h 分别调 check_market_structure，direction 匹配则得分 = confidence*3

# A2: _score_trend_ema(df_1d, df_4h) → 0-10
# 对 1d/4h 分别调 check_ema_alignment，bullish/bearish=满分，其他=3分

# A3: _score_trend_adx(df_1d) → 0-8
# 仅 1d: >=40→8, >=30→6, >=25→4, >=20→2, <20→0

# C3: _score_position_rr_v81(rr_tp2) → 0-7
# >=5→7, >=3.5→7, >=3→6, >=2.5→5, >=2→4, >=1.8→3, >=1.5→2, else→0
```

---

## 你的任务

1. **通读** `trend.py` 的 A1-A3 和 `position.py` 的 C3
2. **重新设计** 每个指标的判断条件和打分梯度
3. **修改代码**，不改函数签名
4. **验证**：`python run_v3_report_no_push.py` 确认无报错
5. **提交**：`git add` + `git commit -m "优化 S 级打分逻辑"`
