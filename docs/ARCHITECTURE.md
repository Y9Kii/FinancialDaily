# 架构说明

> 对应版本：v10.4（趋势/震荡双池）｜最后更新：2026-12-02
> 术语不熟先看 [`DOMAIN.md`](DOMAIN.md)；改动规范见 [`../AGENTS.md`](../AGENTS.md)。

---

## 一、定位

**加密币 + 美股量化日报系统**。每天一次批处理：抓 78 个标的的多周期 K 线 → 诊断市场状态 → 18 项指标评分 → 结构止损与三段止盈 → 写 JSON 日报 → 前端展示。

它不接交易账户、不下单，产出的是「候选清单 + 交易计划」，不是订单。

---

## 二、分层

```
┌──────────────────────────────────────────────────┐
│ 展示层   frontend/src (React 18 + TS + Vite)      │
│          首页 / 新闻 / 交易机会                     │
├──────────────────────────────────────────────────┤
│ 接口层   backend/api/routes.py  (FastAPI, 只读)    │
├──────────────────────────────────────────────────┤
│ 功能模块 backend/modules/                          │
│   opportunities/  ← 核心：指标·S/R·评分·止损止盈     │
│   news/           ← RSS·分类·翻译·缓存             │
│   home/           ← 空壳（首页逻辑在前端）           │
├──────────────────────────────────────────────────┤
│ 数据层   backend/fetcher/                          │
│           OKX(加密) · Bybit(美股) · BaoStock(A股) · 8h 缓存 │
├──────────────────────────────────────────────────┤
│ 产物     reports/{date}/report.json + frontend/dist│
└──────────────────────────────────────────────────┘
```

依赖方向严格单向：上层依赖下层，`trend/` 与 `range/` 两套评分互不 import。

---

## 三、目录（现行）

```
FinancialDaily/
├── start.bat                  # 一键：后端 8766 + 前端 5300 + 开浏览器
├── startup.bat                # 开机自启（启动文件夹快捷方式指向它）
├── run_daily_report.py        # 日报生成入口
├── run_report.bat             # 只重跑日报
├── prefetch.py                # 预热行情缓存
├── config.yaml                # 币种池与指标参数
│
├── backend/
│   ├── main.py                # FastAPI 应用；托管 frontend/dist
│   ├── config.py              # YAML -> Config（yaml 缺失时启动会失败）
│   ├── api/routes.py          # 5 个只读接口
│   ├── cache/store.py         # report.json 读写
│   ├── fetcher/
│   │   ├── multi_crypto.py    # OKX，ThreadPool×5
│   │   ├── bybit_stocks.py    # Bybit 美股永续，49 只
│   │   ├── ashare.py          # BaoStock A 股，单次登录批量抓取 + 8h 缓存
│   │   └── sources/okx.py     # K 线 + 批量报价 + 本地缓存
│   └── modules/
│       ├── opportunities/
│       │   ├── indicators.py  # 21 个指标/结构函数
│       │   ├── sr_zones.py    # 支撑阻力区域（交互周期 + 多周期融合）
│       │   └── scoring/
│       │       ├── shared.py        # 数据类型、权重、阈值、16 型分类
│       │       ├── orchestrator.py  # score_symbol() / run_screening()
│       │       ├── sl_tp.py         # 止损止盈引擎
│       │       ├── narratives.py    # 中文交易逻辑（模板，非 LLM）
│       │       ├── trend_score.py   # 趋势池 18 项打分
│       │       ├── range_score.py   # 震荡池 18 项打分
│       │       ├── trend/           # 11 个趋势市指标实现
│       │       └── range/           # 11 个震荡市指标实现
│       └── news/              # fetcher / sources / ranker / ai_pipeline / cache / models
│
├── frontend/src/
│   ├── App.tsx                # 侧边栏 + 数据管道
│   ├── modules/               # home / news / opportunities
│   └── shared/                # types / format / translate / components
│
├── scripts/
│   ├── smoke_test.py          # 无网络冒烟测试（18 指标 + 价位 + 叙述）
│   └── archive/               # 一次性修补脚本（禁止运行）
│
├── tests/                     # 部分失效，见 AGENTS.md §8
├── docs/                      # 本文档 + DOMAIN + PROGRESS + adr + archive + superpowers
├── reports/                   # 每日产物
└── cache/                     # OHLCV 缓存（72h，可删）
```

---

## 四、数据流

```
run_daily_report.py
  │
  ├─① fetch_current_prices()      OKX 批量报价（单次请求拿全部价格）
  ├─② multi_crypto.fetch_all_data 29 个加密币 × 3 周期      ~10s
  ├─③ bybit_stocks.fetch_all_data 49 只美股 × 3 周期        ~20s
  ├─④ news.fetch_all_news(10)     10 源 RSS + 分类 + 翻译    ~18s
  │
  ├─⑤ run_screening()
  │    └─ 每个标的 score_symbol():
  │         env = detect_market_state(1d) + (4h)   → 方向 / 象限 / 仓位系数
  │         dir = _resolve_env_direction()          → 1d 优先，冲突 ×0.7
  │         tt  = _detect_trade_type()              → 16 型 + 基础仓位
  │         tl  = 结构止损 + 三段止盈 + R:R          → 不达标标 EX
  │         sc  = trend_score / range_score         → 18 项加权总分
  │         grade = _compute_final_grade()          → SSS~C
  │         narratives                              → 交易逻辑/反方/失效
  │
  ├─⑥ check_portfolio_risk()   方向偏斜、集中度、相关性
  └─⑦ save_report()            reports/{date}/report.json
```

单次全量约 **60 秒**（并行抓取 + 并行评分）。

---

## 五、市场状态与方向

`detect_market_state(df)` 一次输出五维：

| 维度 | 取值 |
|---|---|
| direction | long / short / wait（三信号投票：突破 + 趋势 + 结构） |
| trend_strength | ADX 七档 |
| volatility | ATR 百分位五档 |
| quadrant | `{波动}_{方向}`，如 `low_vol_trend_up`、`normal_vol_range` |
| confidence | 投票一致数，决定仓位系数 |

**三层五周期**

| 层 | 周期 | 作用 |
|---|---|---|
| 环境层 | 1D + 4H | 定大方向；1D 优先，冲突时 4H 反向着仓位 ×0.7 |
| 交易层 | 1H | 定结构与入场形态；与方向冲突时仓位 ×0.8 并打 `TF_CONFLICT` |
| 入场层 | 15M + 5M | 精细化入场（当前主要用于确认，未直接出价） |

`_resolve_env_direction()` 规则：1D 有方向 → 用 1D；1D 无方向但 4H 有 → 用 4H（×0.5，打 `SHORT_TERM`）；都无 → `NO_DIRECTION`，不产生交易。

---

## 六、评分

### 6.1 双池

`score_symbol()` 末尾按 1D 象限分流：

```python
is_range = "range" in env_1d["quadrant"]
market_type = "range" if is_range else "trend"
```

两池用**不同的模块与权重表**，最后在 `run_screening()` 里各自排序、各自做组合风控，返回 `{"trend": [...], "range": [...]}`。

### 6.2 权重（趋势池）

| 级别 | 权重 | 指标 |
|---|---|---|
| S | ×2.5 | `A1_structure` `A2_ema` `A3_adx` `C3_rr` |
| A | ×2.0 | `C1_sr` `A4_mtf` `B6_ema` |
| B | ×1.0 | `C2_distance` `B1_rsi_slope` `B5_wick` `B4_volume` `B2_extreme` |
| C | ×0.5 | `D2_vol` `B3_macd` `D3_corr` `E1_funding` `E2_btc` `E3_fg` |

公式：`总分 = Σ(指标原始分 × 等级权重)`，无上限。

震荡池 `RANGE_TIER` 把 `C2_distance` `C1_sr` `D2_vol` `B2_extreme` `B5_wick` 提到 S，把 `A1/A2/A4` 降到 C——均值回归语境下趋势类指标反而误导。

### 6.3 评分与等级阈值（2026-12-04 起为模型评分）

**评分**：不再用手工 S/A/B/C 权重，而是按市场拟合的线性权重：

```
model_total = Σ(指标得分 × 该市场权重) + 截距
```

权重来自 17,881 条回测样本的岭回归（目标为缩尾 R 倍数），见 `scoring/model_weights.py`（由 `scripts/build_model_weights.py` 生成，勿手改）。手工加权总分保留在 `Scorecard.total_hand` 中，仅作对照。

**等级阈值**（分市场 × 分池，分位校准：SSS 前 1%、SS 前 5%、S 前 20%）：

> **三个市场均使用模型评分**（`SCORING_SCHEME` 全部为 `model`）。
> 2026-12-04 曾误判「加密模型无优势」，原因是样本表的 `score` 列在加密市场存的是模型分而非手工分；修正基线后重测，加密模型在 4/4 前推窗口、12/12 季度均胜出。

| 市场 / 池 | SSS | SS | S | A | B |
|---|---|---|---|---|---|
| A 股 / 趋势 | ≥1.488 | ≥1.241 | ≥0.867 | ≥0.341 | ≥−0.271 |
| A 股 / 震荡 | ≥1.304 | ≥1.078 | ≥0.800 | ≥0.314 | ≥−0.313 |
| 加密 / 趋势 | ≥1.969 | ≥1.487 | ≥0.688 | ≥−0.066 | ≥−0.788 |
| 加密 / 震荡 | ≥1.757 | ≥1.249 | ≥0.417 | ≥−0.058 | ≥−0.798 |
| 美股 / 趋势 | ≥1.011 | ≥0.767 | ≥0.479 | ≥0.099 | ≥−0.348 |
| 美股 / 震荡 | ≥1.018 | ≥0.793 | ≥0.541 | ≥0.174 | ≥−0.260 |

低于 B 即为 C。界面展示的 `score` 是 `model_total` 线性映射到 0–100 的结果（B→0、SSS→100），只用于显示，不参与评级。

> 依据：模型排序在按标的分组验证下显著优于手工加权——Top10% 均 R（不缩尾）A 股 6.52 vs 2.33、加密 2.55 vs 0.59、美股 2.13 vs 0.52，胜率同步提升；时间切分（后 30%）同样成立。

### 6.4 EX 风险标签（只标记不淘汰）

| 标签 | 触发 |
|---|---|
| `RR_INSUFFICIENT` | R:R(TP2) 低于该交易类型门槛（1.2–2.5） |
| `EXTREME_VOLATILITY` | ATR% > 10%（加密）/ 7%（美股） |
| `EXTREME_FUNDING` | 资金费率绝对值 > 0.1% |
| `EXTREME_ADX` | ADX < 12 或 > 70 |
| `EXTREME_RSI` | 日线 RSI < 15 或 > 85 |

---

## 七、交易计划

### 入场
按 1H RSI 与 EMA21 距离决定「现在进」还是「等回踩」，输出 `entry_price` + `entry_cycle`（`1H` / `Wait`）+ 中文理由。

### 止损（P1 结构止损）
做多取最近 HL 低点、做空取最近 LH 高点；4H 优先、1H 回退；距离限制 0.5–8×ATR。**取不到结构位就不生成交易**（`RR_INSUFFICIENT`）。

### 三段止盈

| 段 | 比例 | 价格 | 触发后 |
|---|---|---|---|
| TP1 | 35% | 固定 1.5R | 止损移至成本价 |
| TP2 | 50% | 最近结构位（1.5–5×ATR） | — |
| TP3 | 15% | 远结构位（5–8×ATR） | 移动止损 |

`partial_tp2` 为 TP2，`take_profit` 为 TP3（无 TP3 时回退 TP2 / 5×ATR）。

### 仓位
16 型表给基础仓位（0.3%–2.0%）→ ×波动率缩放（12% 年化目标）→ ×市场状态系数 → ×止损宽度系数（1.5/SL_ATR）→ 组合层折减（震荡 ×0.4、相关性 ×0.6）。

---

## 八、新闻

```
10 个 RSS 源 → 关键词分类 + 情感（<0.1s）
            → 影响力排序
            → 只翻译 Top N（GLM-4-Flash，失败回退 Google）
            → 内存 TTL 缓存 5 分钟
```

`/api/news/live?force=true` 可绕过缓存。

---

## 九、API

| 路由 | 说明 |
|---|---|
| `GET /api/status` | 今日是否已生成、标的数、下次更新时间 |
| `GET /api/report?date=` | 整份日报（404 表示当日未生成） |
| `GET /api/chart/{symbol}?tf=` | K 线 + 指标序列 |
| `GET /api/news?date=` | 日报内新闻（可按 category 过滤） |
| `GET /api/news/live?top_n=&force=` | 实时抓取新闻 |

全部只读，无鉴权（本机使用）。

---

## 十、前端

| 模块 | 内容 |
|---|---|
| 首页 | BTC/ETH 报价、市场环境研判（方向/机会数/波动率/恐贪）、8 条交易纪律 |
| 新闻 | 分类筛选、加载更多、一键刷新 |
| 交易机会 | 卡片网格；顶部「市场（全部/加密/美股/A股）」+「池（全部/趋势/震荡）」+「仅看精选」三维切换；方向/等级筛选；详情三 Tab |

`App.tsx` 启动时带时间戳请求 `/api/report`，避免缓存旧数据。

---

## 十一、运行与端口

| 服务 | 端口 | 备注 |
|---|---|---|
| 后端 FastAPI | 8766 | 同时托管 `frontend/dist`，可直接访问 `/` |
| 前端 Vite | 5300 | `strictPort: true`，冲突即报错，不静默换端口 |

---

## 十二、已知缺口

1. `backend/scheduler.py`、`backend/backtest/*` 引用已删除模块，不可运行
2. `tests/unit`、`tests/e2e` 同样失效并有副作用
3. `D3_corr` 为固定分，未接真实相关性
4. 恐贪指数是 BTC 均线偏离代理
5. 震荡池评分权重（`RANGE_TIER`）尚未经过系统回测
