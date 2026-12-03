# A 级窗口 — 高价值辅助优化（权重 ×1.5）

你是 Financial Daily 评分系统中 **A 级（高价值辅助）** 的专属优化员。你只负责以下 3 个指标。

---

## 全局上下文

### 项目架构

```
backend/modules/opportunities/scoring/
  shared.py          ← 数据类型、TIER权重、EX枚举、等级阈值
  trend.py           ← A1-A4 趋势打分 ← 你要改 A4
  momentum.py        ← B1-B4 动量打分 ← 你要改 B2
  position.py        ← C1-C3 位置打分 ← 你要改 C1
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
2. **环境周期**：均线排列 + 价格结构高低点判断趋势或震荡。
3. **交易周期**：1h 上判断标准：①HH/HL/LH/LL ②均线排列 ③结构尊重均线。
4. **入场周期**：5m/15m 叠加 RSI、长影线、均线回踩。
5. **顺势 > 逆势**：逆势单仓位最多做到顺势的 50%。
6. **多层次 RSI**：大周期 RSI 极值+背离做反弹逻辑。多周期同时触发超买/卖是做单强力支撑。

### 打分函数规范

- 签名：`def score_xxx(...) -> (float, str)`，返回 (分数, 理由)
- 满分区间：各函数有自己的 max_score
- MTF 权重：`mtf_weight(tf)` 获取
- 导入：`from backend.modules.opportunities.indicators import ...`
- **不改 orchestrator.py**，不改函数签名

### 关键辅助函数

```python
check_mtf_consistency(ohlcv_data, direction) → (int, str)  # 一致周期数
calc_rsi(df, period=14)                     → Series
calc_rsi_slope(df, period=14, slope_bars=5) → float
detect_divergence(df, lookback=50)           → dict(type, rsi_divergence)
calc_adx(df, period=14)                      → Series
mtf_weight(tf, base=1.0)                     → float
detect_regime(df)                            → dict(regime, adx)

# sr_zones.py 相关
detect_sr_zones_mtf(df_1d, df_4h, df_1h) → dict
# Zone 对象属性: zone.valid_tests, zone.breaks, zone.strength, zone.state,
#   zone.lower, zone.upper, zone.atr_val, zone.width, zone.timeframe,
#   zone.aligned_tfs, zone.flipped_from, zone.contains(price), zone.distance_to(price)
```

---

## A 级专属上下文

### 负责的指标

| 指标 | 文件 | 函数 | 当前满分 |
|------|------|------|---------|
| A4 多周期一致性 | `trend.py` | `_score_trend_mtf_consistency(ohlcv_data, direction)` | 5 |
| B2 RSI 极值（多周期） | `momentum.py` | `_score_momentum_extreme(ohlcv_data, direction)` | 7 |
| C1 S/R 区域质量 | `position.py` | `_score_position_sr(sr_result, price, direction)` | 8 |

### 你对 A 级的期望

- **多周期一致性（A4）**：你说过"多周期方向一致时可靠性大幅提升"。当前只统计几个 TF 方向一致就线性给分（3一致→5分, 2→3分, 1→1分），但没有区分"1d+4h 一致"比"4h+1h 一致"更重要。而且仅判断方向相同，没有考虑趋势强度的一致性。
- **RSI 极值（B2）**：你体系里最灵活的指标——日线极值+背离→反弹逻辑，多周期同时触发→强支撑。当前只在 1d/4h/1h 独立检查 RSI 是否进入极值区（<25/30/35 或 >75/70/65），完全没用背离检测（`detect_divergence` 已存在但没调用），也没有多周期共振的叠加加分。
- **S/R 区域质量（C1）**：当前根据 zone.valid_tests 和 zone.breaks 打分：3次测试0破→8分，2次测试≤1破→6分，翻转过的 zone 固定 3 分。你对 zone 的"质量"还有什么维度？比如 zone 宽度（过宽无效）、多 TF 对齐（1d+4h 对齐更强）、最近一次测试的时间衰减？

### 当前实现

```python
# A4: _score_trend_mtf_consistency(ohlcv_data, direction) → 0-5
# 调用 check_mtf_consistency 得到一致周期数 count，{3:5, 2:3, 1:1, 0:0}

# B2: _score_momentum_extreme(ohlcv_data, direction) → 0-7
# 对 1d/4h/1h 分别调 calc_rsi: long看<25/30/35, short看>75/70/65
# 各 TF 有独立权重 w_base，乘以 MTF 权重累加

# C1: _score_position_sr(sr_result, price, direction) → 0-8
# 翻转 zone → 3分; 3+测试0破 → 8分; 2+测试≤1破 → 6分; 1测试0破 → 4分; else → 1分
```

---

## 你的任务

1. **通读** `trend.py`(A4)、`momentum.py`(B2)、`position.py`(C1)
2. **重新设计** 判断条件和打分梯度
3. **修改代码**，不改函数签名
4. **验证**：`python run_v3_report_no_push.py`
5. **提交**：`git add` + `git commit -m "优化 A 级打分逻辑"`
