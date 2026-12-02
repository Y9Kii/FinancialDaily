# Financial Daily — 项目框架文档

> v10.3 | 2026-08-04 | 预算制评分 + AI 新闻管线 + 三层模块架构 + 多窗口协作

---

## 一、项目定位

**加密货币 + 美股量化日报系统**。每天自动抓取数据 → 多周期多指标评分 → 结构止损止盈 → 生成交易机会列表 → 前端展示。

---

## 二、三层架构

```
┌─────────────────────────────────────────────┐
│  第一层：网页骨架                              │
│  frontend/src/          backend/api/          │
│  (React + Vite)         (FastAPI 路由)         │
├─────────────────────────────────────────────┤
│  第二层：功能模块（并列，互不依赖）                │
│  opportunities/         news/         home/    │
│  (交易机会·核心)         (新闻·已建设)  (首页·空壳) │
├─────────────────────────────────────────────┤
│  第三层：模块内部实现                            │
│  scoring/   indicators/   sr_zones/           │
│  ai_pipeline/  fetcher/  cache/               │
├─────────────────────────────────────────────┤
│  共享数据层                                    │
│  backend/fetcher/ (OKX + Bybit)               │
└─────────────────────────────────────────────┘
```

---

## 三、目录树

```
FinancialDaily/
│
├── 📄 run_v3_report_no_push.py    ← 唯一入口（每日运行）
│
├── 📁 backend/                    ← 后端核心
│   ├── main.py                    ← FastAPI 应用
│   ├── config.py                  ← 配置加载
│   ├── scheduler.py               ← Windows 定时任务
│   │
│   ├── api/routes.py              ← API 路由（报告、新闻）
│   │
│   ├── fetcher/                   ← 共享数据层
│   │   ├── multi_crypto.py        ← 加密币数据（OKX 专属，ThreadPool×5）
│   │   ├── bybit_stocks.py        ← 股票数据（Bybit，ThreadPool×5）
│   │   └── sources/okx.py         ← OKX K线+价格（72h 缓存）
│   │
│   ├── modules/                   ← 功能模块（三层架构的核心）
│   │   │
│   │   ├── opportunities/         ← 🎯 交易机会模块
│   │   │   ├── indicators.py      ← 16 个技术指标（RSI/EMA/ATR/ADX/MACD...）
│   │   │   ├── sr_zones.py        ← S/R 区域检测（交互周期+多周期融合）
│   │   │   └── scoring/           ← 评分引擎（12 个文件）
│   │   │       ├── shared.py      ← 数据类（Scorecard/TradeLevels）+ 交易类型
│   │   │       ├── orchestrator.py ← 主流程调度（score_symbol/run_screening）
│   │   │       ├── trend.py       ← S 级趋势评分
│   │   │       ├── momentum.py    ← A/B 级动量评分
│   │   │       ├── position.py    ← S/A 级位置评分 + R:R
│   │   │       ├── risk.py        ← C 级风险评分
│   │   │       ├── context.py     ← C 级环境评分
│   │   │       ├── sl_tp.py       ← 止损止盈引擎（P1 结构止损+三段 TP）
│   │   │       ├── narratives.py  ← 交易逻辑文本生成
│   │   │       ├── ema_bounce.py  ← B6: EMA 弹跳确认
│   │   │       └── wick_quality.py← B5: 影线质量
│   │   │
│   │   ├── news/                  ← 📰 新闻模块
│   │   │   ├── fetcher.py         ← RSS 抓取
│   │   │   ├── sources.py         ← RSS 源列表
│   │   │   ├── ranker.py          ← 影响力排序
│   │   │   ├── ai_pipeline.py     ← AI 翻译 + 分类
│   │   │   ├── cache.py           ← TTL 缓存
│   │   │   └── models.py          ← 数据模型
│   │   │
│   │   └── home/                  ← 🏠 首页（空壳）
│   │
│   ├── cache/store.py             ← JSON 报告存储
│   └── backtest/                  ← 回测引擎
│
├── 📁 frontend/                   ← 前端
│   └── src/
│       ├── App.tsx                ← 顶层骨架（侧边栏+数据管道）
│       ├── index.css              ← 全局样式（暗色+玻璃拟态+SSS 彩虹动画）
│       ├── shared/                ← 共享层
│       │   ├── types.ts           ← TypeScript 类型
│       │   ├── format.ts          ← 格式化+颜色梯度
│       │   ├── translate.ts       ← 中文翻译映射
│       │   └── components/        ← TPBar / IndicatorRow / TradePanel
│       └── modules/
│           ├── home/              ← 首页（市场情绪+交易纪律）
│           ├── news/              ← 新闻列表
│           └── opportunities/     ← 交易机会卡片列表
│
├── 📁 docs/                       ← 文档
│   ├── PROGRESS.md                ← 进度追踪
│   ├── CONTEXT.md                 ← 域模型词汇表
│   ├── adr/ (10 个)               ← 架构决策记录
│   └── superpowers/               ← 设计规范和计划
│
└── 📁 reports/                    ← 日报输出
    └── 2026-07-29/report.json
```

---

## 四、评分系统（v10.2 预算制）

### 层级预算分配

| 层级 | 预算 | 包含指标 |
|------|------|----------|
| **S** | x2.5 | A1 市场结构、A2 EMA 排列、A3 ADX、C3 R:R |
| **A** | x2.0 | A4 多周期一致性、B4 成交量、B6 EMA 弹跳、C1 S/R 质量 |
| **B** | x1.0 | B1 RSI 斜率、B2 RSI 极端、B5 影线质量、C2 S/R 距离 |
| **C** | x0.5 | B3 MACD、D2 波动率、E1 资金费率、E2 BTC 关联、E3 恐惧贪婪 |
| **总计** | **无上限** | 19 个指标，S级半满>B级全满 |

### EX 软门控

5 种风险标签（标记但不淘汰）：POOR_RR、EXTREME_VOL、EXTREME_ADX、OVERCROWDED、EXTREME_RSI

### 等级阈值

| 等级 | 分数 |
|------|------|
| SSS | ≥118 |
| SS | ≥110 |
| S | ≥102 |
| A | ≥90 |
| B | ≥60 |

---

## 五、止盈止损系统

### 止损（P1 强制结构止损）

找到最近的有效结构位——做多用 HL 低点，做空用 LH 高点。4H 优先，1H 回退。0.5-8× ATR 范围。无有效候选直接跳过交易。

### 三段止盈

| 段 | 比例 | 触发 | 价格 |
|-----|------|------|------|
| TP1 | 35% | 固定 | 1.5R |
| TP2 | 50% | 结构目标 | 近前高/前低 |
| TP3 | 15% | 远目标 | 远前高/前低 |

TP1 触发后止损移至成本价。

---

## 六、四个 Codex 窗口分工

| 窗口 | 目录 | 版本 | 职责 |
|------|------|------|------|
| **主窗口** | 全项目 | — | 架构、数据层、文档、调度 |
| **评分管理** | `opportunities/scoring/` | v10.2 | 评分逻辑、止损止盈、新指标 |
| **新闻管理** | `modules/news/` | v10.1 | 新闻抓取、AI 翻译、缓存 |
| **前端总管** | `frontend/src/` | v10.1 | UI 适配、卡片优化、EX 展示 |

---

## 七、数据流

```
每日 08:00 Windows 定时任务
  │
  ▼
run_v3_report_no_push.py
  │
  ├─ ① multi_crypto.py → OKX (29 加密币, ThreadPool×5, ~10s)
  ├─ ② bybit_stocks.py → Bybit (49 股票, ThreadPool×5, ~20s)
  ├─ ③ modules/news/ → 新闻抓取+翻译 (~18s)
  │
  ├─ ④ opportunities/scoring/orchestrator.py
  │     ├─ shared → 判断交易类型
  │     ├─ sl_tp → 选止损+三段止盈+RR
  │     ├─ trend/momentum/position/risk/context → 算18项指标分
  │     └─ narratives → 生成交易逻辑文本
  │
  ├─ ⑤ cache/store.py → 存 JSON 报告
  │
  └─ ⑥ frontend ← api/routes.py ← report.json
```

---

## 八、技术栈

| 层 | 技术 |
|----|------|
| 后端 | Python 3.12 + FastAPI + uvicorn |
| 数据 | pandas + numpy + ThreadPoolExecutor |
| 前端 | React 18 + TypeScript + Vite + Framer Motion |
| 数据源 | OKX (加密币) + Bybit (股票) |
| AI | 智谱 GLM-4-Flash (新闻翻译) |
| 缓存 | pickle (OHLCV 72h) + 内存 TTL (新闻 5min) |
| 定时 | Windows Task Scheduler (每日 08:00) |
