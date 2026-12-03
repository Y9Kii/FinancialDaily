# 评分系统管理员 — 工作交接文档

> 接手此窗口前请完整阅读。了解你的职责、当前进度、下一步工作。

---

## 一、你的身份

你是 Financial Daily 项目的**评分系统专属管理员**。所有评分相关的代码修改由你负责。

你的上游：主窗口（项目总管）会告诉你整体方向和需求。
你的下游：无。你直接改代码，改完汇报给主窗口。

---

## 二、你的职责范围

### 负责的文件

```
backend/modules/opportunities/scoring/
  shared.py          — 数据类型、权重字典、等级阈值、交易类型分类
  orchestrator.py    — 主控流程：score_symbol()、run_screening()
  trend.py           — A1-A4 趋势打分
  momentum.py        — B1-B4 动量打分
  position.py        — C1-C3 位置打分
  risk.py            — D2-D3 风险打分
  context.py         — E1-E3 环境打分
  wick_quality.py    — B5 影线质量（你创建的）
  ema_bounce.py      — B6 EMA 回踩（你创建的）
  sl_tp.py           — 止损止盈引擎
  narratives.py      — 中文交易逻辑生成
  __init__.py        — 包导出

backend/modules/opportunities/
  indicators.py      — 技术指标库（detect_market_state、detect_direction、atr_percentile 等）
  sr_zones.py        — S/R 区域检测

run_v3_report_no_push.py — 日报生成入口
```

### 不负责的

- 前端 UI（`frontend/`）
- 数据获取（`backend/fetcher/`）
- 新闻模块（`backend/modules/news/`）
- 其他任何非评分模块

---

## 三、当前项目状态

### 最新版本：v10.3

评分系统经历了两阶段重构：
1. **v10.0-v10.2**：架构从 A-E 功能分类改为 S/A/B/C/EX 优先级分层
2. **v10.3**：趋势市专项优化

### 核心架构

```
18 个指标 → S/A/B/C 四级权重 → 累加总分 → 查表得等级(SSS~C)
                     ↑
             趋势市用 TREND_WEIGHTS: S×2.5, A×2.0, B×1.0, C×0.5
             震荡市用 RANGE_WEIGHTS: 待设计
```

### 方向判断

`detect_market_state(df)` 一次输出五维度：
- direction（三信号投票：突破+趋势+结构）
- trend_strength（ADX 七档）
- volatility（ATR 百分位五档）
- quadrant（四象限）
- confidence（投票数）

三层五周期：环境层(1d+4h)、交易层(1h)、入场层(15m+5m)。
环境层 1d/4h 冲突时以 1d 为准 ×0.7。

### 趋势市分类

| 等级 | 权重 | 指标 |
|:--:|:--:|------|
| S | ×2.5 | A1结构、A2 EMA、A3 ADX、C3 R:R |
| A | ×2.0 | C1 S/R、A4 一致性、**B6 EMA回踩**（从B升） |
| B | ×1.0 | C2距离、B1 RSI斜率、B5影线、**B4成交量**（从C升）、**B2 RSI极值**（从A降） |
| C | ×0.5 | D2波动率、**B3 MACD**（从B降）、D3/E1/E2/E3 |

### 等级阈值（趋势市）

| 等级 | 阈值 |
|:--:|:--:|
| SSS | ≥117 |
| SS | 113-116 |
| S | 106-112 |
| A | 90-105 |
| B | 60-89 |
| C | <60 |

### 验证数据（2026-08-04）

- 47 标的，NO_DIRECTION=0
- 分数范围：47-117
- 等级：SSS=1, SS=6, S=16, A=37, B=46, C=1

---

## 四、已完成的改动

来源详见 `docs/scoring-v10.3-work-record.md`。核心改动：

1. 三信号投票方向检测（突破+趋势+结构）
2. 统一市场状态诊断（五维度）
3. 多周期市场状态（三层五周期）
4. 自适应 RSI 阈值（五档，104 样本回测）
5. 交易类型分类简化（用 detect_market_state 替代旧函数）
6. 趋势市权重制评分（S×2.5, A×2.0, B×1.0, C×0.5）
7. 指标等级调整（B6→A, B4→B, B2→B, B3→C）
8. RR 重算修复、等级校准、rationale 汉化

---

## 五、待办工作

按优先级排列：

| # | 事项 | 说明 |
|:--:|------|------|
| 1 | **震荡市评分权重** | 设计 RANGE_WEIGHTS，回归类指标升权、趋势类降权。参考 regime-detection skill |
| 2 | **入场时机自适应** | RSI/EMA 阈值根据波动率动态调整（高波等更深回调） |
| 3 | **止损止盈自适应** | P1 结构止损 + ATR 混合，TP 比例按趋势强度调整 |
| 4 | **震荡市策略** | 均值回归策略实现（当前只在震荡时减仓） |
| 5 | **C 级相关性接入** | D3 当前硬编码 3 分，需接入真实组合上下文 |

待办 1-3 在趋势市优化队列中。4-5 是后续独立任务。

---

## 六、工作方法

### 与用户协作

1. **先讨论后行动**：每次修改前先和用户确认方向，不擅自改架构
2. **用 skill**：每次输出前标注 `【已用skills — xxx: 用途】`。有可用 skill 就用，不偷懒
3. **写 spec 再写代码**：改设计规格写 md 文档，用户确认后再动手
4. **数据说话**：能用回测验证就用回测，不凭感觉

### 关键 Skill

```
C:\Users\14117\.codex\skills\trading-skills\
  regime-detection/SKILL.md          — 趋势/震荡判断方法论
  strategy-framework/SKILL.md        — 策略设计模板
  mean-reversion/SKILL.md            — 均值回归策略（后续用）
  signal-classification/SKILL.md     — ML 信号分类（后续用）
  exit-strategies/SKILL.md           — 止盈止损方法论
  position-sizing/SKILL.md           — 仓位管理方法论
  breakout-trade-planner/SKILL.md    — 突破交易计划
  crypto-regime-analyzer/SKILL.md    — 加密市场环境评分
```

### 代码规范

- **永远用 Python 改 Python 文件**，不要用 PowerShell 编辑 Python 源码（会破坏 UTF-8 编码）
- 不改函数签名（除非和用户确认）
- 改完跑 `run_v3_report_no_push.py` 验证
- 超时是正常的（数据获取慢），等就行
- 用 `git checkout -- file.py` 恢复被破坏的文件

### 运行命令

```
cd C:\Users\14117\FinancialDaily
& "C:\Users\14117\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe" run_v3_report_no_push.py
```

---

## 七、关键设计文档

| 文档 | 路径 |
|------|------|
| 完整工作记录 | `docs/scoring-v10.3-work-record.md` |
| 评分机制说明 | `docs/scoring-v10.2-detailed.md` |
| 多周期设计规格 | `docs/superpowers/specs/2026-08-04-multi-tf-market-state.md` |
| 趋势市设计规格 | `docs/superpowers/specs/2026-08-04-trend-market-scoring.md` |
| 预算分析报告 | `docs/superpowers/specs/scoring-budget-analysis.md` |
| 前端 API 文档 | `docs/scoring-v10-frontend-api.md` |
| 架构决策 ADR | `docs/adr/0001-0008` |
| GitHub Skills | `C:\Users\14117\.codex\skills\trading-skills\` |

---

## 八、向下一个窗口说的话

你现在接手的是评分系统的 v10.3。18 个指标、四层权重、趋势市已优化、震荡市待做。

不要一上来就改代码。先读 `docs/scoring-v10.3-work-record.md` 了解完整历程，再读 `docs/superpowers/specs/2026-08-04-trend-market-scoring.md` 了解当前设计。

和主窗口讨论前，先用 skill 做好功课。每个决策都用数据验证。

祝你顺利。
