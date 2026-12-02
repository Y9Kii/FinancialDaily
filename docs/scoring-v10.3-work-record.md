# 评分系统 v10.3 完整工作记录

> 2026-08-04 | 从架构重构到趋势市专项优化 | 给主窗口

---

## 一、工作周期

2026-07-28 → 2026-08-04，两个阶段：

- **阶段一 (v10.0-v10.2)**：架构重构，A-E 功能分类 → S/A/B/C/EX 优先级分层
- **阶段二 (v10.3)**：趋势市专项优化，方向判断、多周期诊断、权重动态切换

---

## 二、架构变更（v9.0 → v10.0）

| 维度 | v9.0 | v10.0 |
|------|------|-------|
| 分类方式 | A-E 功能分类 | S/A/B/C/EX 优先级分层 |
| 公式 | 100 分封顶 | 无上限累加制 |
| 指标数 | 17 | 19（+影线质量 +EMA回踩，-止损有效性） |
| 硬门禁 | RR<1.5 跳过标的 | EX 红色标记，不淘汰 |

---

## 三、v10.1-v10.2 关键改动

### 预算制评分（v10.1）
- 层级权重 ×2.0/1.5/1.0/0.5 → 预算制 S=80, A=40, B=30, C=20（总 170）
- A/B 倒挂修复（A-tier 18% > B-tier 14%）

### 统一市场状态诊断（v10.2）
- `detect_market_state(df)`：五维度（方向+趋势强度+波动率+象限+确认度）
- `detect_direction(df)`：三信号投票（突破+趋势+结构）
- `atr_percentile()`：ATR 百分位排名
- NO_DIRECTION：43% → 0%

### 多周期市场状态（v10.2）
- 三层五周期：环境层(1d+4h)、交易层(1h)、入场层(15m+5m)
- `_resolve_env_direction()`：1d/4h 冲突决议（1d 优先 ×0.7）
- 删除旧 `detect_regime` 和 `ranging_count` 仓位折扣

### 自适应 RSI 阈值（v10.2）
- 基于 104 样本 OKX 回测，五档校准
- 高波市场假信号从 56% → 10%

### 交易类型分类简化（v10.2）
- 不再调用 `check_market_structure` 和 `check_ema_alignment`
- 趋势对齐直接用 `detect_market_state.direction` 比对

### RR 修复 + 等级校准 + 汉化
- fallback 止损后重算 `rr_tp2`
- `context.py`、`risk.py` 等模块 rationale 汉化

---

## 四、v10.3 — 趋势市评分系统

### 4.1 设计原则

趋势市中，顺应趋势方向的指标（结构、EMA、ADX）信号可靠性高；逆势指标（RSI 极值、MACD）帮倒忙。来自 regime-detection skill 的策略矩阵。

### 4.2 权重制替代预算制

| 等级 | 权重 | 含义 |
|:--:|:--:|------|
| S | ×2.5 | S 级任意指标 50% 得分（8.8）仍高于 B 级满分（8.0） |
| A | ×2.0 | |
| B | ×1.0 | 基准线 |
| C | ×0.5 | |

公式：`总分 = Σ(指标原始得分 × 趋势市等级权重)`

### 4.3 趋势市分类调整

| 指标 | 旧等级 | 新等级 | 理由 |
|------|:--:|:--:|------|
| B6 EMA 回踩 | B | **A** | 趋势市最有效入场信号 |
| B4 成交量 | C | **B** | 趋势突破需量确认 |
| B2 RSI 极值 | A | **B** | 趋势中超买/超卖持续失效 |
| B3 MACD | B | **C** | 趋势中频繁假交叉 |

### 4.4 等级阈值

| 等级 | 阈值 | 占比(47标的) |
|:--:|:--:|:--:|
| SSS | ≥117 | 2% |
| SS | 113-116 | 11% |
| S | 106-112 | 21% |
| A | 90-105 | 45% |
| B | 60-89 | 19% |
| C | <60 | 2% |

---

## 五、新增函数清单

| 函数 | 文件 | 作用 |
|------|------|------|
| `detect_market_state(df)` | indicators.py | 五维度统一诊断 |
| `detect_direction(df)` | indicators.py | 三信号投票方向 |
| `atr_percentile()` | indicators.py | ATR 百分位排名 |
| `rsi_thresholds(label)` | indicators.py | 自适应 RSI 阈值 |
| `_resolve_env_direction()` | orchestrator.py | 1d/4h 冲突决议 |

---

## 六、涉及文件总览

| 文件 | 改动 |
|------|------|
| `indicators.py` | +5 函数（市场状态、方向、百分位、RSI阈值） |
| `orchestrator.py` | 多TF诊断、预算制→权重制、交易类型参数 |
| `shared.py` | +TREND_WEIGHTS、等级阈值多次校准、分类简化 |
| `trend.py` | ADX 七档+DI方向性、结构三维、EMA五级 |
| `momentum.py` | RSI 四档+背离+共振、15m MACD 三信号源 |
| `position.py` | RR 梯度修复、S/R 四维度、C2 侧向否决 |
| `wick_quality.py` | **新建** Pin Bar 识别 + 9 档梯度 |
| `ema_bounce.py` | **新建** 触碰容差 0.5%、15m EMA55 |
| `context.py` | 汉化、自适应费率、BTC 强度因子 |
| `risk.py` | 汉化、波动率区间扩展 |
| `__init__.py` | 导出更新 |
| `run_v3_report_no_push.py` | +`rr_tp2` +`ex_tags` JSON 序列化 |

---

## 七、跑分验证

```
2026-08-04 实测: 47 标的, NO_DIRECTION=0
分数范围: 47-117
等级分布: SSS=1, SS=6, S=16, A=37, B=46, C=1
```

---

## 八、待办事项

| 优先级 | 事项 | 状态 |
|:--:|------|:--:|
| P1 | 震荡市评分权重设计 | 待做 |
| P2 | 入场时机自适应（RSI/EMA 阈值跟波动率） | 待做 |
| P3 | 止损止盈自适应（P1+ATR 混合、TP 比例自适应） | 待做 |
| P4 | 震荡市策略实现（均值回归） | 待做 |

---

## 九、相关文档索引

| 文档 | 路径 |
|------|------|
| 评分机制完整说明 | `docs/scoring-v10.2-detailed.md` |
| 多周期设计规格 | `docs/superpowers/specs/2026-08-04-multi-tf-market-state.md` |
| 趋势市设计规格 | `docs/superpowers/specs/2026-08-04-trend-market-scoring.md` |
| 预算分析（七交易员） | `docs/superpowers/specs/scoring-budget-analysis.md` |
| 前端 API 文档 | `docs/scoring-v10-frontend-api.md` |
| v10.3 变更记录 | `docs/scoring-v10.3-changes.md` |


---

## ??v10.4 ? ???? + ?????

### 10.1 ????

??/??????????
- `run_screening()` ?? `{"trend": [...], "range": [...]}`
- ?? JSON ? `trend_picks` / `range_picks` ???
- ??????????????

### 10.2 ?????

```text
scoring/
  trend/   (11 files)  ? ????????? trend.py/momentum.py/position.py ???
  range/   (11 files)  ? ?????????????????
  trend_score.py       ? import scoring.trend.*
  range_score.py       ? import scoring.range.*
  orchestrator.py      ? ??????
```

???????????? import?`orchestrator.py` ? 550 ???? 440 ??

### 10.3 ??? RANGE_TIER v2

?????????(S: C2/C1/D2) ? ???(S: B2) ? ???(S: B5)
5S/3A/3B/7C????? 3S/2A/5B/8C?

### 10.4 range/ ????

| ?? | ?? | ?? |
|------|:--:|------|
| structure.py | ???? trend? | ????/?? |
| adx.py | ???? trend? | ADX???? |
| rsi.py | ???? trend? | RSI???? |
| macd.py | ???? trend? | ?????? |
| position.py | ???? | C2?????? |
| wick.py | ???? trend? | ??Pin Bar |
| ema_bounce.py | ???? trend? | ????? |
| ema.py, mtf.py, volume.py | ? trend | ???? |

