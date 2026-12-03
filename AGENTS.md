# AGENTS.md — FinancialDaily 协作约定

> 面向在本仓库工作的 AI Agent 与人类开发者。**动手前请完整读一遍。**
> 本文件与 `docs/ARCHITECTURE.md`、`docs/DOMAIN.md` 共同构成唯一的权威说明。

---

## 1. 项目一句话

本地运行的**加密币 + 美股量化日报系统**：
抓取 78 个标的（29 加密币 + 49 美股永续）的 K 线 → 多周期市场状态诊断 → 18 项指标分级加权评分 → 结构止损 + 三段止盈 → 输出 JSON 日报 → React 面板展示。

它**不连接交易账户、不下单**，只产出交易参考。

---

## 2. 环境与常用命令

| 用途 | 命令 |
|---|---|
| Python 解释器 | `C:\Users\14117\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe` |
| 生成当日日报 | `python run_daily_report.py`（约 60 秒，需联网） |
| 预热缓存 | `python prefetch.py` |
| 启动后端 | `python -m uvicorn backend.main:app --host 127.0.0.1 --port 8766` |
| 启动前端 | `cd frontend && npm run dev`（固定 5300，strictPort） |
| 一键启动 | 双击 `start.bat` |
| 只重跑日报 | 双击 `run_report.bat` |
| 冒烟测试 | `python scripts/smoke_test.py`（无需网络，约 3 秒） |
| 单元测试 | `pytest tests -q`（**注意第 8 节，部分测试当前是坏的**） |

**端口约定**：后端 `8766`，前端 `5300`。
前端故意开启 `strictPort` —— 端口被占时**直接报错**，不允许 Vite 静默顺延到别的端口（曾经因此打开成另一个项目的页面）。

---

## 3. 目录边界

| 目录 | 职责 | 改动自由度 |
|---|---|---|
| `backend/modules/opportunities/` | 指标、S/R、评分、止损止盈 | 核心，谨慎 |
| `backend/modules/news/` | RSS 抓取、分类、翻译、缓存 | 可改 |
| `backend/fetcher/` | OKX / Bybit 数据层 | 谨慎（影响全部上游） |
| `backend/api/` | 只读 API | 可改 |
| `frontend/src/` | React 面板 | 可改 |
| `tests/` | 测试 | 可改 |
| `scripts/` | 工具脚本（`smoke_test.py` 有效） | 可改 |
| `scripts/archive/` | **一次性修补脚本，跑完即废弃** | **禁止再运行** |
| `docs/` | 现行文档 | 需同步更新 |
| `../../02 项目记录/` | 当前进度、历史记录、研究笔记 | **只读，不要改** |
| `../../04 历史版本/` | v7–v10 设计规格与优化报告 | **只读** |
| `reports/` | 每日产物 | 不手工编辑 |
| `cache/` | OHLCV 缓存（72h） | 可随时删 |

---

## 4. 不可破坏的契约

改动以下任何一项，都视为破坏性变更，必须同步更新文档与前端类型：

1. **`reports/{date}/report.json` 顶层字段**
   `date` / `meta` / `market_snapshot` / `news` / `trend_picks` / `range_picks` / `picks` / `supplementary`

2. **每张 pick 的字段**
   必须包含 `details`（**恰好 18 项**）、`trade_levels`、`trade_type`、`risk_tags`、`ex_tags`、`trade_logic`、`bear_case`、`invalidation`。

3. **评分权重与阈值**
   - 趋势市：`TREND_WEIGHTS` = S×2.5 / A×2.0 / B×1.0 / C×0.5
   - 震荡市：`RANGE_TIER`（另一套映射，均值回归类升权）
   - 等级阈值：`shared._compute_final_grade()`，趋势市 117/113/106/90/60，震荡市 118/108/95/75/48
   - 改动权重或阈值后，必须重新跑 `scripts/smoke_test.py` 并记录新的分布

4. **18 项指标 ID**
   `A1_structure` `A2_ema` `A3_adx` `A4_mtf` `B1_rsi_slope` `B2_extreme` `B3_macd` `B4_volume`
   `B5_wick` `B6_ema` `C1_sr` `C2_distance` `C3_rr` `D2_vol` `D3_corr` `E1_funding` `E2_btc` `E3_fg`
   前端 `format.ts` 依赖这些 ID 做中文映射，改名会静默显示英文。

5. **API 路由**
   `/api/status` `/api/report` `/api/chart/{symbol}` `/api/news` `/api/news/live`

6. **路径必须是相对的**
   缓存目录一律用 `Path(__file__)` 推导，**禁止写死 `C:\Users\...` 绝对路径**（换机器 / 搬家即失效）。

---

## 5. 改动流程

1. 先读 `docs/ARCHITECTURE.md`（骨架）和 `docs/DOMAIN.md`（术语）
2. 小步改，一次只做一件事
3. 跑第 6 节验证清单
4. 在 `CHANGELOG.md` 追加一条（日期 + 改了什么 + 为什么）

**不要**在没有验证的情况下声称「已完成」「测试通过」。

---

## 6. 验证清单（提交前必跑）

```powershell
cd C:\Users\14117\Desktop\FinancialDaily
$py = "C:\Users\14117\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"

# 1) 导入冒烟
& $py -c "import sys; sys.path.insert(0,'.'); from backend.main import app; print('import OK')"

# 2) 评分流水线冒烟（不需要网络）
& $py scripts/smoke_test.py

# 3) 后端可启动 + 能出数据
& $py -m uvicorn backend.main:app --port 8766
# 另开窗口: curl http://127.0.0.1:8766/api/status

# 4) 工作区只含预期改动
git status --porcelain
```

数据抓取相关改动，还要额外跑一次 `python run_daily_report.py` 并检查 `reports/{今天}/report.json` 的 `meta.picks_count` 是否合理（不应为 0）。

---

## 7. 编码规范

- **Python 文件必须用编辑器/Python 改，禁止用 PowerShell 重写**——会破坏 UTF-8 中文（本项目历史文档里已有乱码教训）
- 所有文本文件保持 **UTF-8 无 BOM**；`.bat` 含中文时首行加 `chcp 65001 >nul`
- 新代码用 `logging`，不要再用 `print`
- **禁止新增裸 `except:`**；捕获后至少 `logger.warning(...)`
- 数值阈值尽量集中在 `shared.py`，不要散落在业务函数里

---

## 8. 已知失效模块（改动前必看）

| 模块 | 状态 | 说明 |
|---|---|---|
| `backend/scheduler.py` | **不可用** | import 已删除的 `backend.fetcher.crypto` / `backend.analysis.screener`；`main.py` 已注释掉调度 |
| `backend/backtest/*` | **不可用** | import 已删除的 `backend.fetcher.binance` |
| `tests/unit/test_indicators.py` | **跑不通** | import 已删除的 `backend.analysis.indicators` |
| `tests/e2e/test_report.py` | **有副作用** | 会覆盖 `reports/2026-07-25` 的真实归档 |

在上述模块修复前，`pytest tests` 一定失败——**这是已知状态，不是新引入的回归**。

---

## 9. 禁止事项

1. **不碰 `C:\Users\14117\Desktop\食序项目`**——那是另一个项目，与本报无关。
2. **不擅自启停进程、改端口、删除用户数据**；动手前先说明并征得同意。
3. **密钥不入库**：`config.yaml` 里仍有推送 key，迁移到 `.env` 后应清空。
4. 不提交 `cache/`、`reports/`、`node_modules/`、`__pycache__/`。
5. 不删除 `../../02 项目记录/`、`../../04 历史版本/` 里的历史材料——它们是决策依据。

---

## 10. 文档地图

| 文档 | 内容 |
|---|---|
| `README.md` | 项目定位、快速开始 |
| `AGENTS.md` | 本文件：协作与开发约定 |
| `docs/ARCHITECTURE.md` | 分层、数据流、评分与交易计划、API |
| `docs/DOMAIN.md` | 领域术语表（结构/区间/多周期/软门控…） |
| `../../02 项目记录/当前进度与交接/` | 版本演进与待办 |
| `CHANGELOG.md` | 精简版本历史 |
| `docs/adr/` | 12 篇架构决策记录 |
| `../../02 项目记录/历史记录/` | v10.x 优化报告、旧交接（历史） |
| `../../04 历史版本/设计规格/` | 设计规格与实施计划（历史） |
| `../../02 项目记录/研究笔记/技能库/` | 技能库使用指南 |
| `../../02 项目记录/研究笔记/行动方案/` | 面向未来的行动方案 |
