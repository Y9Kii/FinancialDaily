# 震荡/趋势双池分离 — 设计规格

> 2026-08-04 | 池分离架构 | domain-modeling + regime-detection + strategy-framework 指导


## 一、设计目标

评分系统从"混排单池"改为"判定后分池"：

```
symbol → detect_market_state(df_1d) → "range" in quadrant?
  ├─ range → range_pool → RANGE_TIER 权重 → RANGE 阈值 → 独立排名
  └─ trend → trend_pool → TREND_TIER 权重 → TREND 阈值 → 独立排名
```

两个池完全独立：各自的权重、各自的阈值、各自的排名。UI 按 tab 切换展示。

## 二、核心改动

### 2.1 更新 RANGE_TIER（三周期框架）

| 等级 | 指标 | 所属层 | 角色 |
|:--:|------|:--:|------|
| S | C2_distance | 环境 | 价格在区间什么位置——不靠边不进 |
| S | C1_sr | 环境 | 边界靠不靠谱——测试过几次、破没破过 |
| S | D2_vol | 环境 | 低波震荡是天堂、高波震荡是陷阱 |
| S | B2_extreme | 交易 | RSI 极值——均值回归的扳机 |
| S | B5_wick | 入场 | 边界 Pin Bar 拒绝——确认不是假突破 |
| A | B1_rsi_slope | 交易 | RSI 往对侧边界移动的速度 |
| A | A3_adx | 交易 | 反向给分：ADX<20 确认震荡 |
| A | B6_ema | 入场 | 中轴线 EMA 回踩确认 |
| B | B3_macd | 入场 | 柱状图极值辅助 |
| B | B4_volume | 入场 | 边界放量=拒绝确认 |
| B | C3_rr | 入场 | 目标对侧边界、止损区间外 |
| C | A1_structure | — | 趋势类压制 |
| C | A2_ema | — | 趋势类压制 |
| C | A4_mtf | — | 趋势类压制 |
| C | D3_corr | — | 环境噪音 |
| C | E1_funding | — | 环境噪音 |
| C | E2_btc | — | 环境噪音 |
| C | E3_fg | — | 环境噪音 |

与旧版 RANGE_TIER 差异：

| 指标 | 旧 | 新 | 原因 |
|------|:--:|:--:|------|
| C3_rr | S | B | 算账是入场后的事，不跟环境和扳机同级 |
| D2_vol | B | S | 环境层核心——低波才做、高波不做 |
| C1_sr | A | S | 环境层核心——边界不靠谱一切免谈 |
| B5_wick | A | S | 入场层核心——扣扳机的确认信号 |
| A3_adx | C | A | 交易层——反向确认震荡有效 |
| B1_rsi_slope | B | A | 交易层——RSI移动方向 |

### 2.2 池分离：run_screening 返回双池

```python
def run_screening(crypto_data, stock_data, prices, config):
    ...
    trend_pool = []
    range_pool = []
    
    for sym, tf_data in all_symbols.items():
        sc = score_symbol(sym, at, tf_data, prices, btc_change, fg)
        if sc is None: continue
        
        # Scorecard now carries market_type
        if getattr(sc, 'market_type', 'trend') == 'range':
            range_pool.append(sc)
        else:
            trend_pool.append(sc)
    
    trend_pool.sort(key=lambda x: x.total, reverse=True)
    range_pool.sort(key=lambda x: x.total, reverse=True)
    
    trend_pool = check_portfolio_risk(trend_pool)
    range_pool = check_portfolio_risk(range_pool)
    
    return {"trend": trend_pool, "range": range_pool}
```

**Scorecard 新增字段**：`market_type: str = "trend"`

`score_symbol()` 内部设置 `c.market_type = market_type`（已有 `market_type` 局部变量，赋给 Scorecard 即可）。

### 2.3 报告输出：双数组

```json
{
  "date": "2026-08-04",
  "meta": {
    "trend_count": 28,
    "range_count": 18,
    ...
  },
  "trend_picks": [ ... ],   // 按趋势市分数降序，rank 独立从 1 开始
  "range_picks": [ ... ],   // 按震荡市分数降序，rank 独立从 1 开始
  "picks": [ ... ]          // 保留合并视图，向后兼容
}
```

### 2.4 控制台输出：分池打印

```
=== 趋势市 (28 picks) ===
  #1 ORCL  [stock] long  Sc:129.8 (SSS)
  ...

=== 震荡市 (18 picks) ===
  #1 XLM   [crypto] short Sc:91.0 (S)
  ...
```

### 2.5 等级阈值：震荡市重估算

旧版 RANGE_TIER（3S 级）理论最高 131 分。新版（5S 级）理论最高约 143 分。阈值需上调：

| 等级 | 旧阈值 | 新阈值（估算） | 比例 |
|:--:|:--:|:--:|:--:|
| SSS | ≥110 | ≥118 | 82% |
| SS | ≥100 | ≥108 | 75% |
| S | ≥88 | ≥95 | 66% |
| A | ≥70 | ≥75 | 52% |
| B | ≥45 | ≥48 | 33% |
| C | <45 | <48 | — |

**注意**：此为理论估算，实测后精调。标记为 `PRELIMINARY`。

## 三、实施步骤

| # | 步骤 | 文件 |
|:--:|------|------|
| 1 | 更新 `RANGE_TIER` | `shared.py` |
| 2 | 更新 `_compute_final_grade` 震荡阈值 | `shared.py` |
| 3 | `Scorecard` 新增 `market_type` 字段 | `shared.py` |
| 4 | `score_symbol` 设置 `c.market_type` | `orchestrator.py` |
| 5 | `run_screening` 返回 `{"trend": [], "range": []}` | `orchestrator.py` |
| 6 | 报告生成：双数组 + 分池打印 | `run_v3_report_no_push.py` |
| 7 | 跑日报验证分池效果和阈值分布 | 验证 |

**不在此次范围的**（留待双轨打分）：
- A3 ADX 反向打分逻辑
- B2 RSI 极值震荡打分逻辑
- C2 距离三周期区分逻辑
- B5/B6 震荡入场逻辑

## 四、潜在问题与对策

| 问题 | 对策 |
|------|------|
| 震荡阈值是估算的，5S 级后分布未知 | 跑完实测后精调，阈值注释 `PRELIMINARY` |
| `check_portfolio_risk` 原来是混排的，分池后各自检查 | 对 trend/range 池分别调用，逻辑不变 |
| 前端需要改 UI 支持 tab | 不在评分模块范围。数据格式支持 `trend_picks`/`range_picks`，前端自行消费 |
| 符号在趋势和震荡之间切换（日边界） | 以 1d quadrant 为准。ADX~20 附近的边界标的自然分到某一池 |
| `_detect_trade_type` 里的 `ranging_count` 减仓逻辑 | 不变。震荡池标的 `position_pct` 会被自动压低，符合 regime-detection 的建议 |
