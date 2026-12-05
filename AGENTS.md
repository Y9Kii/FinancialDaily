# AGENTS.md — FinancialDaily 协作约定

> 面向在本仓库工作的 AI Agent 与人类开发者。**动手前请完整读一遍。**
> 本文件与 `docs/ARCHITECTURE.md`、`docs/DOMAIN.md` 共同构成唯一的权威说明。
> 项目级规则见 `../../00 从这里开始/项目管理总纲.md`。

---

## 1. 项目一句话

本地运行的**加密币 + 美股量化日报系统**：
抓取 78 个标的（29 加密币 + 49 美股永续）的 K 线 → 多周期市场状态诊断 → 18 项指标分级加权评分 → 结构止损 + 三段止盈 → 输出 JSON 日报 → React 面板展示。

它**不连接交易账户、不下单**，只产出交易参考。

---

## 2. 环境与常用命令

| 用途 | 命令 |
|---|---|
| Python 解释器 | `.\.venv\Scripts\python.exe`（由 `setup.bat` 创建；未建 venv 时用 `python`） |
| 生成当日日报 | `python run_daily_report.py`（约 60–90 秒，需联网） |
| 预热缓存 | `python prefetch.py` |
| 启动后端 | `python -m uvicorn backend.main:app --host 127.0.0.1 --port 8766` |
| 启动前端 | `cd frontend && npm run dev`（固定 5300，strictPort） |
| 一键启动 | 双击 `start.bat` |
| 只重跑日报 | 双击 `run_report.bat` |
| 冒烟测试 | `python scripts/smoke_test.py`（无需网络，约 3 秒） |
| 单元测试 | `pytest tests -q`（当前 16 个全部通过） |

**端口约定**：后端 `8766`，前端 `5300`。
前端故意开启 `strictPort`——端口被占时**直接报错**，不允许 Vite 静默顺延（曾因此打开成另一个项目的页面）。

**网络**：若通过代理访问 GitHub，需为 git 单独配置（git 不读系统代理）：
`git config --global http.proxy http://127.0.0.1:<端口>`。代理未开启时 `git push` 会超时，属环境问题，不是仓库问题。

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
| `docs/` | 现行技术文档 | 需同步更新 |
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
   必须包含 `details`（**恰好 18 项**）、`trade_levels`、`trade_type`、`risk_tags`、`ex_tags`、`trade_logic`、`bear_case`、`invalidation`、`market`、`gate_pass`。

3. **评分权重与阈值**
   - 趋势市：`TREND_WEIGHTS` = S×2.5 / A×2.0 / B×1.0 / C×0.5
   - 震荡市：`RANGE_TIER`（另一套映射，均值回归类升权）
   - 评分方式：三市场均用 `MODEL_WEIGHTS`（`SCORING_SCHEME` 全为 model）
   - 训练样本使用 **v2**：`reports/_probe/samples_v2.parquet`（成交过滤 + 30 天标签 + 唯一性权重）
   - 重训流程：`set FD_SAMPLES=<v2路径>` → `build_model_weights.py` → `gen_model_weights.py`
   - 手工权重表与阈值保留作回退；对比时用 `hand_total` 列，不要用 `score`
   - 改动权重或阈值后，必须重跑 `scripts/smoke_test.py` 并记录新的分布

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
2. 从 `main` 切出功能分支（见第 10 节）
3. 小步改，一次只做一件事
4. 跑第 6 节验证清单
5. 在 `CHANGELOG.md` 的「未发布」区追加一条（日期 + 改了什么 + 为什么）
6. 提交 → 推送 → 开 PR → 等明确同意后合并

**不要**在没有验证的情况下声称「已完成」「测试通过」。

---

## 6. 验证清单（提交前必跑）

```powershell
cd <项目目录>
$py = ".\.venv\Scripts\python.exe"   # 未建 venv 时用 python

# 1) 导入冒烟
& $py -c "import sys; sys.path.insert(0,'.'); from backend.main import app; print('import OK')"

# 2) 评分流水线冒烟（不需要网络）
& $py scripts/smoke_test.py

# 3) 单元测试
& $py -m pytest tests -q

# 4) 后端可启动 + 能出数据
& $py -m uvicorn backend.main:app --port 8766
# 另开窗口: curl http://127.0.0.1:8766/api/status

# 5) 工作区只含预期改动
git status --porcelain
```

数据抓取相关改动，还要额外跑一次 `python run_daily_report.py`，并检查 `reports/{今天}/report.json` 的 `meta.picks_count` 是否合理（不应为 0）。

---

## 7. 编码规范

- **Python 文件必须用编辑器改，禁止用 PowerShell 重写**——会破坏 UTF-8 中文（历史文档已有乱码教训，`Get-Content` 显示乱码不代表文件坏了，用 UTF-8 读取验证）
- 所有文本文件保持 **UTF-8 无 BOM**；`.bat` 含中文时首行加 `chcp 65001 >nul`
- 新代码用 `logging`，不要再用 `print`
- **禁止新增裸 `except:`**；捕获后至少 `logger.warning(...)`
- 数值阈值尽量集中在 `shared.py`，不要散落在业务函数里

---

## 8. 已知限制与历史修复

### 当前限制（截至 2026-12-03）

| 项 | 说明 |
|---|---|
| 等级通胀（已修） | 旧阈值 117 导致 SSS 占 39%；2026-12-03 已换成分市场分位阈值，新日报 SSS≈0–1% |
| 恐惧贪婪 | 是 BTC 相对 50 日均线偏离的代理值，不是真实 F&G 指数 |
| `change_24h` | 股票多为 0（只有收盘价推算） |
| `D3_corr` | 固定 3 分，未接真实相关性矩阵 |
| 回测 | `backend/backtest/` 可导入，但结果未接入日报 |
| CI | 尚未配置 |

### 已修复（勿再当作已知故障）

| 时间 | 模块 | 修复内容 |
|---|---|---|
| 2026-12-03 | `backend/scheduler.py` | 重写为调用唯一入口，可正常导入 |
| 2026-12-03 | `backend/backtest/*` | 改用 `multi_crypto`，适配 `run_screening` 的字典返回 |
| 2026-12-03 | `tests/unit`、`tests/e2e` | 修正导入；e2e 改用 `tmp_path`，不再覆盖真实归档 |
| 2026-12-03 | `backend/api/routes.py` | 跨天自动回退到最近一份报告，消除 0–8 点「暂无数据」 |
| 2026-12-03 | `backend/modules/news/ai_pipeline.py` | 重写：定界符隔离 + 枚举校验 + 单一调用路径 |
| 2026-12-03 | 微信推送 | 第三方中转（Server酱 / PushPlus）已整体移除 |

---

## 9. 禁止事项

1. **不修改本项目之外的私人项目目录**——另一个项目只可作为管理方式的只读参考。
2. **不擅自启停进程、改端口、删除用户数据**；动手前先说明并征得同意。
3. **密钥不入库**：任何 token / key / webhook 只放环境变量或本地 `.env`（已被忽略），不写进 `config.yaml`。
4. 不提交 `cache/`、`reports/`、`node_modules/`、`__pycache__/`、`.env`。
5. 不删除 `../../02 项目记录/`、`../../04 历史版本/` 里的历史材料。
6. **不 force push、不在 `main` 上直接开发**。

---

## 10. 分支、提交与推送

### 分支模型

| 分支 | 用途 |
|---|---|
| `main` | 稳定分支，**只读**；只能通过 PR 合入 |
| `feat/<主题>` | 新功能 |
| `fix/<主题>` | 缺陷修复 |
| `docs/<主题>` | 文档与规范 |
| `chore/<主题>` | 依赖、构建、杂务 |

### 提交流程

1. 从最新 `main` 切分支：`git checkout main && git pull --ff-only && git checkout -b feat/xxx`
2. 只暂存明确要提交的文件，不用 `git add -A` 盲加
3. 提交信息用中文，动词开头：`fix: 修复跨天日报 404`、`docs: 补充版本规范`
4. 推送：`git push -u origin <分支>`
5. 开 PR：`gh pr create --base main --head <分支>`
6. **等用户明确同意后再合并**（PR 描述里必须写：改了什么、为什么、验证结果）
7. 合并后本地快进：`git checkout main && git pull --ff-only`
8. 如果快进失败，说明本地有分叉，**先查原因，不要强行 merge 或 reset**

### 硬规则

- 不 force push（`--force`、`--force-with-lease` 默认禁止）
- 不在 `main` 上直接提交
- PR 未获同意前不合并
- 合并方式优先 squash 或普通 merge，保持 `main` 线性可快进

---

## 11. 版本与发布

### 版本格式

`主版本.次版本.修订号`，例如 `10.4.0`。唯一来源是仓库根目录的 `VERSION` 文件。

| 位 | 何时递增 |
|---|---|
| 主版本 | 架构或对外契约发生不兼容变化（如 report.json 结构重写） |
| 次版本 | 一组完整功能或明显能力提升（如新增震荡池评分） |
| 修订号 | 兼容性修复、小幅优化、文档与配置调整 |

### 记录规则

1. 开发中的改动一律写进 `CHANGELOG.md` 的 **`[未发布]`** 区，不提前改 `VERSION` 的发布日期语义
2. 正式发布时才：更新 `VERSION` → 把 `[未发布]` 改为 `[x.y.z] — 日期` → 打 tag `v<x.y.z>`
3. **不补造 tag、不倒填历史发布**；没发版就不打 tag
4. 界面方案编号（V3/V5.1 之类）与产品版本是两回事，不要混用
5. 涉及第 4 节契约的改动，至少升**次版本**

### 当前版本

`VERSION` = `10.4.0`，**未发布、无 tag**。首个正式发布建议在等级阈值校准与 CI 就绪后进行。

---

## 12. 文档地图

| 文档 | 内容 |
|---|---|
| `README.md` | 项目定位、快速开始 |
| `AGENTS.md` | 本文件：协作、分支、版本约定 |
| `VERSION` | 当前版本号（唯一来源） |
| `CHANGELOG.md` | 版本历史与未发布变更 |
| `docs/ARCHITECTURE.md` | 分层、数据流、评分与交易计划、API |
| `docs/DOMAIN.md` | 领域术语表 |
| `docs/adr/` | 12 篇架构决策记录 |
| `../../00 从这里开始/` | 项目管理总纲、总览、文件索引 |
| `../../02 项目记录/` | 当前进度与交接、历史记录、研究笔记 |
| `../../04 历史版本/设计规格/` | 设计规格与实施计划（历史） |
