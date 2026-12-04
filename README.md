# Financial Daily

![CI](https://github.com/Y9Kii/FinancialDaily/actions/workflows/ci.yml/badge.svg)
![Python](https://img.shields.io/badge/python-3.12-blue)
![License](https://img.shields.io/badge/license-MIT-green)

> 加密币 + 美股 + A 股量化日报：每天 1 分钟，把三个市场压缩成一张按分数排序的交易机会清单。

本地运行，不接交易账户、不下单，**仅供研究参考，不构成投资建议**。

---

## 界面预览

<img src="docs/images/home.png" width="900" alt="首页：市场环境研判与交易纪律" />

<img src="docs/images/opportunities.png" width="900" alt="交易机会：等级、评分与三段止盈" />

<img src="docs/images/news.png" width="900" alt="市场新闻：分类、情感与来源" />

---

## 它解决什么问题

手动翻 78 个标的的 K 线、算 RSI/EMA/ADX、比盈亏比，一天要两三个小时，而且不同心情得出不同结论。

这个系统把整套流程固定成流水线：

```
抓数据 → 判市场状态 → 定交易类型 → 18 指标打分 → 排等级 → 算止损止盈与仓位 → 出日报
```

同一份行情，永远得出同一个结论；算不出有效止损、或盈亏比不达标的标的，**直接不出现**。

---

## 它输出什么

每天一个 `reports/YYYY-MM-DD/report.json`，前端渲染成三块：

| 模块 | 内容 |
|---|---|
| **首页** | BTC/ETH 报价、市场环境研判（方向/机会数量/波动率）、8 条交易纪律 |
| **新闻** | 10 个 RSS 源聚合，AI 分类 + 中文翻译，按影响力排序 |
| **交易机会** | 卡片列表：等级徽章、方向、EX 风险标记、三段止盈进度条、失效条件、建议仓位；点开可看 18 项评分明细与中文交易逻辑 |

等级从高到低：`SSS → SS → S → A → B → C`；另有 5 类 EX 风险标签（盈亏比不足、波动率极端、资金费率极端、ADX 极端、RSI 极端），只标记不淘汰。

---

## 快速开始

### 前置

- Windows（启动脚本为 `.bat`）
- Python 3.10+（建议 3.12）
- Node.js 18+（仅前端需要）

### 安装

**方式一（推荐）**：双击 **`setup.bat`**，自动创建 `.venv` 并安装依赖。

**方式二（手动）**：

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
cd frontend
npm install
```

### 生成日报

```powershell
.\.venv\Scripts\python.exe run_daily_report.py
```

约 60 秒。结果写入 `reports/{今天}/report.json`。

### 打开界面

双击 **`start.bat`**（起后端 8766 + 前端 5300 + 打开浏览器）。

或者分别启动：

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --port 8766
cd frontend; npm run dev          # http://localhost:5300
```

> 后端自己也托管了 `frontend/dist`，所以 **`http://localhost:8766`** 直接就是个可用站点（适合只看不改）。

---

## 目录结构

```
FinancialDaily/
├── start.bat               # 一键启动
├── setup.bat               # 首次安装：建 .venv 并装依赖
├── run_daily_report.py     # 日报生成入口
├── run_report.bat          # 只重跑日报
├── startup.bat             # 开机自启（启动文件夹快捷方式指向它）
├── prefetch.py             # 预热行情缓存
├── config.yaml             # 币种池、指标参数
├── requirements.txt
├── AGENTS.md               # 协作与开发约定（改代码前先读）
├── backend/
│   ├── main.py             # FastAPI 应用
│   ├── api/routes.py       # 5 个只读接口
│   ├── fetcher/            # OKX(加密) + Bybit(美股) + BaoStock(A股) + 缓存
│   ├── modules/
│   │   ├── opportunities/  # 指标、S/R 区域、评分、止损止盈
│   │   └── news/           # RSS、分类、翻译、TTL 缓存
│   ├── cache/store.py      # JSON 日报读写
│   └── backtest/           # 回测（当前失效，见 AGENTS.md §8）
├── frontend/               # React 18 + TS + Vite
├── scripts/
│   ├── smoke_test.py       # 无网络冒烟测试
│   └── archive/            # 一次性修补脚本（禁止运行）
├── docs/                   # 架构、术语、进度、ADR、历史归档
├── reports/                # 每日产物
└── cache/                  # OHLCV 缓存（可删）
```

---

## 评分体系（摘要）

**18 项指标 → 分市场线性权重（2026-12-04 起）**

权重不是手调的，而是用 17,881 条回测样本按市场拟合出来的（岭回归，目标为实际 R 倍数），见 `scoring/model_weights.py`。当前各市场权重最大的指标：

| 市场 | 正向贡献最大 | 负向（分数越高越该扣） |
|---|---|---|
| A 股 | RSI 斜率、成交量、MACD | RSI 极值、距 S/R、EMA 回踩 |
| 加密 | 成交量、RSI 斜率、多周期 | EMA 排列、距 S/R |
| 美股 | 成交量、RSI 斜率、MACD | RSI 极值、EMA 回踩 |

**效果**（按标的分组验证，Top10% 均 R）：A 股 6.52 vs 手工 2.33，加密 2.55 vs 0.59，美股 2.13 vs 0.52。

**双池**：按 1D 象限把标的分为「趋势池 / 震荡池」，各用一套等级阈值。

**交易计划**：P1 最近有效结构止损（4H 优先、1H 回退，0.5–8×ATR），三段止盈 35%@1.5R + 50%@结构位 + 15%@远目标，TP1 触发后移损至成本价。

**仓位**：16 型基础仓位 0.3%–2.0%，按 12% 年化波动率目标缩放，组合层面再做集中度/相关性折减。

细节见 `docs/ARCHITECTURE.md` 与 `docs/DOMAIN.md`。

---

## 数据源

| 数据 | 来源 | 说明 |
|---|---|---|
| 加密币 K 线 | OKX | 29 个 USDT 交易对，动态发现 |
| 美股 K 线 | Bybit | 49 只美股永续合约 |
| A 股 K 线 | BaoStock | 每日扫 30 只（`config.yaml` 的 `cn.limit`），只做多 |
| 新闻 | 10 个 RSS 源 | CoinDesk / CoinTelegraph / Bloomberg / CNBC / WSJ / Reuters / 金十 等 |
| 新闻翻译 | 智谱 GLM-4-Flash | 失败自动降级 Google 翻译 |

缓存：OHLCV 72 小时（pickle），新闻 5 分钟（内存 TTL）。

---

## 配置

`config.yaml` 管币种池与指标参数。

密钥请放 `.env`（模板见 `.env.example`），**不要写进 `config.yaml`**。

---

## 已知限制

- 股票 `change_24h` 多为 0（只有收盘价推算）
- 「恐惧贪婪指数」是 BTC 对 50 日均线偏离的代理，不是真实 F&G
- `D3 相关性` 当前为固定分，未接真实组合协方差
- `backend/scheduler.py` 与 `backend/backtest/` 引用了已删除模块，暂不可用
- 回测未接入日常流程

---

## 文档

| 文档 | 说明 |
|---|---|
| `AGENTS.md` | 协作与开发约定（改代码前必读） |
| `docs/ARCHITECTURE.md` | 分层架构、数据流、评分与交易计划 |
| `docs/DOMAIN.md` | 领域术语表 |
| `../../02 项目记录/当前进度与交接/` | 版本演进与待办 |
| `CHANGELOG.md` | 精简版本历史 |
| `docs/adr/` | 架构决策记录 |

---

## 免责声明

本项目为个人研究工具，所有信号、评分、价位均为程序输出，**不构成投资建议**。加密资产与美股永续合约风险极高，请自行判断并控制仓位。
