# 评分系统 v10.1 — 前端数据接口文档

> 给前端总管 | 2026-07-29 | 预算制 S/A/B/C/EX 五级体系
> **前端已适配完成 (2026-07-29)** | 兼容层: resolveIndicatorMeta() 兜底 category/max_score

---

## 一、数据来源

前端从 `reports/{date}/report.json` 读取数据。每次运行 `run_v3_report_no_push.py` 生成。

---

## 二、JSON 结构

```json
{
  "date": "2026-07-29",
  "meta": {
    "generated_at": "2026-07-29T...",
    "symbols_analyzed": 78,
    "picks_count": 46
  },
  "market_snapshot": {
    "btc_price": 87654.32,
    "btc_change_24h": -1.7,
    "eth_price": 2345.67,
    "eth_change_24h": -2.1,
    "fear_greed_index": 32
  },
  "news": [ /* 新闻列表，由新闻模块提供 */ ],
  "picks": [ /* 评分结果列表，见下方 */ ]
}
```

---

## 三、picks 数组 — 单个标的完整字段

```json
{
  "rank": 1,
  "symbol": "DOGE",
  "asset_type": "crypto",
  "price": 0.1234,
  "change_24h": -2.5,
  "score": 112.6,
  "direction": "short",
  "cycle_label": "struct: bearish | EMA: bearish [trending/trending/ranging] [shun_da_shun_xiao/da_you_xiao_you] (SSS)",
  "risk_tags": ["RANGING"],
  "ex_tags": ["RR_INSUFFICIENT"],
  "trade_type": {
    "trend_mode": "shun_da_shun_xiao",
    "entry_mode": "da_you_xiao_you",
    "risk_grade": "SSS",
    "position_pct": 1.2,
    "rr_multiplier": 1.5
  },
  "trade_levels": {
    "entry_price": 0.1234,
    "stop_loss": 0.1180,
    "take_profit": 0.1450,
    "entry_cycle": "1H",
    "entry_rationale": "1H RSI=28 oversold, enter now",
    "stop_rationale": "P1 nearest structure (4H) R:R=6.2",
    "target_rationale": "1H far high $0.1450",
    "partial_tp_enabled": true,
    "partial_tp1": 0.1279,
    "partial_tp1_ratio": 0.35,
    "partial_tp1_rationale": "Fixed 1.5R 35% @ $0.1279",
    "partial_tp2": 0.1400,
    "move_stop_to_entry": true
  },
  "trade_logic": "DOGE的做空交易分析。当前得分113分，等级SSS...",
  "bear_case": "对于DOGE的交易计划，以下情况可能导致交易失败...",
  "invalidation": "硬止损价位为$0.1180，价格跌破此位立即离场...",
  "details": [ /* 指标明细数组，见下方 */ ]
}
```

---

## 四、核心渲染字段

### 4.1 等级徽章

| 字段 | 路径 | 说明 |
|------|------|------|
| 等级 | `trade_type.risk_grade` | `"SSS"` / `"SS"` / `"S"` / `"A"` / `"B"` / `"C"` |
| 分数 | `score` | 无上限，当前范围 0-170 |
| 方向 | `direction` | `"long"` / `"short"` / `"wait"` |

**等级阈值**（后端判定，前端只需展示）：

| score | grade |
|------:|-------|
| ≥90 | SSS |
| ≥75 | SS |
| ≥60 | S |
| ≥40 | A |
| ≥20 | B |
| <20 | C |

**渲染建议**：
- SSS: 彩虹渐变色（已有）
- SS: 金色
- S: 银色
- A: 绿色
- B: 灰色
- C: 浅灰色
- `direction == "wait"` 且 `score == 0`: 不显示等级，显示"无方向"

### 4.2 EX 红色标记

| 字段 | 路径 | 说明 |
|------|------|------|
| EX 标签列表 | `ex_tags` | 字符串数组，可能为空 `[]` |

**EX 标签含义**：

| 标签 | 含义 | 建议前端文案 |
|------|------|------------|
| `RR_INSUFFICIENT` | 盈亏比不足 | R:R 不足 |
| `EXTREME_VOLATILITY` | 极端波动率 | 极端波动 |
| `EXTREME_FUNDING` | 极端资金费率 | 费率极端 |
| `EXTREME_ADX` | 极端 ADX | ADX 极端 |
| `EXTREME_RSI` | 极端 RSI | RSI 极端 |

**渲染建议**：
- `ex_tags` 不为空时，在等级徽章旁显示红色边框 EX 标签
- 卡片内用小字列出触发原因（如上表右侧文案）
- EX 标的**不隐藏**，照常显示完整交易计划

### 4.3 风险标签（旧）

| 字段 | 路径 | 说明 |
|------|------|------|
| 风险标签 | `risk_tags` | 字符串数组，如 `["RANGING", "NO_DIRECTION"]` |

二级警告，可用黄色/橙色小标签展示。可折叠。

---

## 五、指标明细（details 数组）

每个元素结构：

```json
{
  "name": "A1_structure",
  "label": "struct+EMA",
  "category": "S",
  "score": 11.5,
  "max_score": 12,
  "rationale": "1D:bearish(c4,rec=3b,3B/1S (ratio 75%))"
}
```

| 字段 | 说明 |
|------|------|
| `name` | 指标 ID（如 `A1_structure`） |
| `label` | 指标短名（如 `struct+EMA`） |
| `category` | 所属层级：`"S"` / `"A"` / `"B"` / `"C"` |
| `score` | 该指标实际得分（原始分，未加权） |
| `max_score` | 该指标满分（原始分） |
| `rationale` | 打分理由（中文或英文） |

### 5.1 层级分组

| category | 层级名 | 颜色建议 | 包含指标 |
|:--:|------|------|------|
| S | 结构核心 | 深蓝/紫 | A1 市场结构, A2 EMA排列, A3 ADX, C3 R:R |
| A | 高价值辅助 | 蓝色 | C1 S/R质量, A4 多周期一致性, B2 RSI极值 |
| B | 入场 buff | 绿色 | B1 RSI斜率, B3 MACD, C2 S/R距离, B5 影线, B6 EMA回踩 |
| C | 仓位调节 | 灰色 | B4 成交量, D2 波动率, E1 费率, E2 BTC相关, E3 恐慌贪婪 |

### 5.2 进度条渲染

每个指标渲染为进度条：

```
[label]  [================----]  score/max_score  (category徽章)
rationale 小字
```

- 进度条比例 = `score / max_score × 100%`
- 满分为 100% 宽度，实际分按比例填充
- 颜色按 category 区分

### 5.3 指标排名（按完成度排序）

建议按 `score / max_score` 比值降序排列，让用户一眼看到哪些指标满分、哪些拖后腿。

---

## 六、交易计划渲染

| 字段 | 路径 | 说明 |
|------|------|------|
| 入场价 | `trade_levels.entry_price` | |
| 止损价 | `trade_levels.stop_loss` | |
| 止盈价 | `trade_levels.take_profit` | 最终目标 |
| 分段止盈 1 | `trade_levels.partial_tp1` | 35%仓位止盈位 |
| 分段止盈 2 | `trade_levels.partial_tp2` | 50%仓位止盈位 |
| 入场理由 | `trade_levels.entry_rationale` | |
| 止损理由 | `trade_levels.stop_rationale` | 含 R:R 值 |
| 目标理由 | `trade_levels.target_rationale` | |
| 仓位建议 | `trade_type.position_pct` | 百分比 |
| 交易逻辑 | `trade_logic` | 中文叙事文本 |
| 反向风险 | `bear_case` | 中文叙事文本 |
| 失效条件 | `invalidation` | 中文叙事文本 |

---

## 七、完整 19 个指标速查表

| name | label | category | max_score |
|------|-------|:--:|:--:|
| A1_structure | struct+EMA | S | 12 |
| A2_ema | EMA alignment | S | 10 |
| A3_adx | ADX | S | 8 |
| C3_rr | R:R | S | 7 |
| C1_sr | S/R quality | A | 8 |
| A4_mtf | MTF consistency | A | 5 |
| B2_extreme | RSI extreme | A | 7 |
| B1_rsi_slope | RSI slope | B | 8 |
| B3_macd | MACD | B | 6 |
| C2_distance | Distance to S/R | B | 5 |
| B5_wick | Wick quality | B | 8 |
| B6_ema | EMA bounce | B | 8 |
| B4_volume | Volume | C | 4 |
| D2_vol | Volatility | C | 4 |
| D3_corr | Correlation | C | 3 |
| E1_funding | Funding rate | C | 2 |
| E2_btc | BTC correlation | C | 2 |
| E3_fg | Fear & Greed | C | 1 |

---

## 八、评分公式（供参考）

```
指标加权分 = (指标实际得分 / 指标满分) × 指标预算

总分 = Σ 所有指标加权分

等级 = 查表(总分)
```

- 每个指标贡献 0 到其预算上限
- 层级总预算: S=80, A=40, B=30, C=20，合计 170
- 总分无上限（实际最高约 170）
