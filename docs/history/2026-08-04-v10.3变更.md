# 评分系统 v10.2 → v10.3 变更记录

> 2026-08-04 | 主窗口整合用

---

## 已完成的改动

### 1. 预算制评分公式

- 层级权重 ×2.0/1.5/1.0/0.5 → 预算制 S=80, A=40, B=30, C=20（总 170）
- 新增 `INDICATOR_BUDGET` 字典，每指标有独立预算上限
- 公式：`总分 = Σ(指标得分/满分 × 指标预算)`
- A/B 倒挂修复：A-tier 18% > B-tier 14%

### 2. 统一市场状态诊断

- `indicators.py` 新增 `detect_market_state(df)`：一次调用输出五维度
- `detect_direction(df)`：三信号投票（突破+趋势+结构）替代旧方向判断
- `atr_percentile()`：ATR 百分位排名
- NO_DIRECTION: 43% → 0%

### 3. 多周期市场状态

- 三层五周期诊断：环境层(1d+4h)、交易层(1h)、入场层(15m+5m)
- `_resolve_env_direction()`：1d/4h 冲突规则决议
- 冲突时以 1d 为准 ×0.7 + DISAGREEMENT 标签
- 1d 无方向时 4h 回退 ×0.5 + SHORT_TERM 标签
- 删除 `detect_regime` 和 `ranging_count` 仓位折扣

### 4. 自适应 RSI 阈值

- `indicators.py` 新增 `rsi_thresholds(volatility_label)`
- 基于 104 样本 OKX 回测校准五档阈值：

| 波动率 | 做多 RSI < | 做空 RSI > |
|------|:--:|:--:|
| 极端低波 | 40 | 56 |
| 低波 | 42 | 55 |
| 正常波 | 38 | 68 |
| 高波 | 52 | 65 |
| 极端高波 | 60 | 74 |

- 高波市场假信号从 56% 降至 10%

### 5. 交易类型分类简化

- `_detect_trade_type` 不再调用 `check_market_structure` 和 `check_ema_alignment`
- 趋势对齐直接比对 `detect_market_state` 的 direction 字段
- RSI 判断从固定阈值改为自适应阈值

### 6. RR 修复 + 等级校准

- fallback 止损后从 `tl.partial_tp2` 重算 `rr_tp2`
- 等级阈值：SSS≥118, SS≥110, S≥102, A≥90, B≥60
- RR 梯度修复：≥3.5 和 ≥5.0 不再同分

### 7. Rationale 汉化

- `context.py` 17/17、`risk.py` 17/17 字符串汉化
- `wick_quality.py`、`ema_bounce.py`、`momentum.py` 部分汉化
- `orchestrator.py` 入场/止损/止盈 rationale 汉化

---

## 新增函数清单

| 函数 | 文件 | 作用 |
|------|------|------|
| `detect_market_state(df)` | indicators.py | 五维度统一诊断 |
| `detect_direction(df)` | indicators.py | 三信号投票方向 |
| `atr_percentile()` | indicators.py | ATR 百分位排名 |
| `rsi_thresholds(label)` | indicators.py | 自适应 RSI 阈值 |
| `_resolve_env_direction()` | orchestrator.py | 1d/4h 冲突决议 |

---

## 涉及文件

| 文件 | 改动类型 |
|------|---------|
| `indicators.py` | +`detect_market_state`, +`detect_direction`, +`atr_percentile`, +`rsi_thresholds` |
| `orchestrator.py` | 多TF诊断, 预算制累加, RR重算, 交易类型参数传递 |
| `shared.py` | +`INDICATOR_BUDGET`, +`EX_CONDITIONS`, 等级阈值, `_detect_trade_type` 简化 |
| `trend.py` | ADX 七档+DI方向性, 结构三维叠加, EMA五级分类 |
| `momentum.py` | RSI 四档极值+背离+共振, 15m优先, MACD三信号源, 成交量汉化 |
| `position.py` | RR梯度修复, S/R四维度, C2侧向否决 |
| `wick_quality.py` | Pin Bar识别, 9档梯度 |
| `ema_bounce.py` | 触碰容差0.5%, 15m EMA55 |
| `context.py` | 汉化, 四档费率, BTC强度因子, 五档恐慌贪婪 |
| `risk.py` | 汉化, 波动率区间扩展 |
| `__init__.py` | 导出更新 |
| `run_v3_report_no_push.py` | +`rr_tp2` +`ex_tags` JSON序列化 |

---

## 跑分验证

```
2026-08-04 实测: 47 标的, NO_DIRECTION=0
最高分: 120.4 (DOGE short)
等级分布: SSS=2, SS=7, S=13, A=15, B=9, C=1
EX 标记: 15/47 (33%)
```
