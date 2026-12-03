# Changelog

本文件只记录**对外可见的行为变化**。详细设计论证见 `../../02 项目记录/当前进度与交接/` 与 `../../02 项目记录/历史记录/`。

---

## [10.5.0] — 2026-12-03 分市场等级阈值

### 变更
- `shared.py` 新增 `GRADE_THRESHOLDS`：**市场 × 池** 共 6 套阈值，由 12,437 条回测样本按分位数校准
- `_compute_final_grade(score, pool, market)` 改为按市场查表；市场未知时回退到加密
- `Scorecard` 新增 `market` 字段；`score_symbol()` 新增 `market` 参数；日报 `pick` 输出 `market`
- 目标分布：SSS 前 1%、SS 前 5%、S 前 20%（累计口径）

### 效果
- 重跑 2026-12-03 日报：SSS 从 **39% → 0%**，SS 6.1%、S 19.7%（单日 66 条，1% 期望不足 1 条）
- 前端「交易机会」新增市场与池双维度切换，A 股页预留（无数据时提示未接入）

### 已知限制
- 样本外 SSS 占比漂移到 0.5%–3.8%，需季度重校准
- 分数与收益的秩相关≈0：只在尾部有效，不能宣称「分数越高越赚」
- A 股标的扩至 120 只后复算（17,881 条样本）：阈值变化 <1.5 分，A 股分级单调性改善（SSS 2.18 → C 0.36）；美股仍异常需单独诊断

---

## [未发布] — 2026-12-03 公开仓库展示层

### 新增
- README 增加 3 张界面截图（`docs/images/`）与 CI / Python / License 徽章
- 新增 **MIT LICENSE**
- 新增 GitHub Actions CI（导入冒烟 + `pytest`）

### 修复
- 首页「市场环境研判」5 个标签显示为 `\uXXXX` 转义码（JSX 属性里误用了转义序列）
- 支持 `?m=home|news|opportunities` 深链，刷新后保持当前模块

---

## [未发布] — 2026-12-03 可移植性改造（公开前）

### 变更
- 新增 `setup.bat`：一键创建 `.venv` 并安装依赖
- `start.bat` / `startup.bat` / `run_report.bat` 改用 `%~dp0` + 项目内 `.venv`，不再依赖固定机器路径
- `backend/fetcher/sources/okx.py` 缓存目录改为相对路径（修复搬家后缓存仍写入旧目录的问题）
- `README.md` / `AGENTS.md` 移除机器绝对路径与私人项目引用

### 说明
- 仓库历史重建为单个初始提交，清除早期提交中的旧密钥与环境信息

---

## [未发布] — 2026-12-03 协作规范与版本策略

### 变更
- 重写 `AGENTS.md`：删去过时的「已知失效模块」，新增分支/PR 流程与版本发布规则
- 新增 `VERSION` 文件（`10.4.0`）作为版本号唯一来源
- 仓库默认分支由 `master` 迁移为 `main`

### 说明
- 此后改动走「功能分支 → PR → 明确同意 → 合并 → 本地快进」，不在 `main` 上直接开发
- 未发布版本不打 tag，不补造历史发布

---

## [未发布] — 2026-12-03 移除第三方微信推送

### 移除
- 删除 `WechatConfig` 及 `Config.wechat` 字段，配置加载不再解析 `wechat` 段（旧配置会被忽略，不会报错）
- 删除 `config.yaml` 中的 `wechat` 段与 `.env.example` 中的 `SCT_KEY` / `PUSHPLUS_TOKEN`
- 删除归档脚本 `scripts/archive/run_v3_report.py`（依赖已不存在的 `push_wechat`，且含旧 token）

### 说明
- 后续若接入微信，将走独立 `notify` 模块（企业微信机器人等），不复用第三方中转

---

## [未发布] — 2026-12-03 目录重组

### 变更
- 仓库下移至 `01 正式应用/financial-daily`，外层改为「00 起步 / 02 记录 / 03 验收 / 04 历史 / 05 备份」的编号结构
- 私人记录（进度、历史报告、设计规格、技能指南）移出仓库，仓库只保留代码与技术文档
- 仓库内 `docs/` 收敛为：`ARCHITECTURE.md`、`DOMAIN.md`、`adr/`、`backend/`、`frontend/`、`README.md`
- 日期型文档统一命名 `YYYY-MM-DD 中文用途.md`

---

## [未发布] — 2026-12-02 项目整理

### 变更
- 目录分层：一次性修补脚本移入 `scripts/archive/`
- 入口重命名：`run_v3_report_no_push.py` → `run_daily_report.py`；`start_daily.bat` → `start.bat`；`手动跑日报.bat` → `run_report.bat`
- 删除失效脚本：`run.bat`、`run_daily.bat`（指向已不存在的 `main.py` / `run_daily.py`）
- 删除失效跳转页：`open_app.html`、`open-daily.html`（指向旧端口 5173）
- 新增：`AGENTS.md`、`README.md`（重写）、`requirements.txt`、`.env.example`、`scripts/smoke_test.py`、`docs/README.md`
- 端口：前端从 5173 固定为 **5300** 并启用 `strictPort`（避免与其他项目端口冲突后静默漂移）
- 修复：`startup.bat` 后端端口 8765 → 8766（与 Vite 代理一致）
- 修复：`bybit_stocks.py` 缓存目录由绝对路径改为基于 `__file__` 推导
- `.gitignore` 补全：`cache/`、`reports/`、`*.pkl`、`.pytest_cache/`、`.env`

### 修复
- **跨天显示「暂无数据」**：`/api/report` 不带日期时，若今日报告尚未生成，自动回退到 `reports/` 下最近一份；`/api/status` 新增 `report_date` 与 `stale` 字段。此前每天 00:00–08:00 页面必然空白。

---

## [v10.4] — 2026-08-04（工作区完成，未发版）

### 新增
- 趋势市 / 震荡市**双池拆分**：`scoring/trend/` 与 `scoring/range/` 各自 11 个模块，互不依赖
- `run_screening()` 返回 `{"trend": [...], "range": [...]}`，日报新增 `trend_picks` / `range_picks`
- 震荡市独立权重表 `RANGE_TIER` 与阈值（118/108/95/75/48）

---

## [v10.3] — 2026-08-04

- 预算制改为**权重制**：S×2.5 / A×2.0 / B×1.0 / C×0.5
- `detect_market_state()` 五维统一诊断（方向/趋势强度/波动率/象限/置信度）
- `detect_direction()` 三信号投票（突破+趋势+结构），无方向比例 43% → 0%
- 三层五周期：环境(1D+4H) / 交易(1H) / 入场(15M+5M)，1D 冲突优先 ×0.7
- 自适应 RSI 阈值（5 档，基于 104 样本回测）
- 并行评分：59s → 37s
- 等级阈值：SSS≥117 / SS≥113 / S≥106 / A≥90 / B≥60

## [v10.2] — 2026-07-29

- 预算制评分（S=80 / A=40 / B=30 / C=20，合计 170）
- 修复 fallback 止损后 R:R 未重算导致的 11 个标的 C3=0
- 等级阈值校准为 118/110/102/90/60，抑制 SSS 通胀
- 评分理由（rationale）全面汉化

## [v10.1] — 2026-07-29

- 新闻管线重排：抓取 → 分类 → 排序 → 只翻译 Top N，82s → 18s（缓存命中 2s）
- 接入智谱 GLM-4-Flash，失败回退 Google 翻译
- 前端：PickCard 重写、TPBar 三段止盈条、DetailModal 三 Tab、等级渐变
- 修复双重翻译与 `scheduler.py` 旧 import 路径

## [v10.0] — 2026-07-28

- 评分从 A–E 功能分类改为 **S/A/B/C/EX 优先级分层**，取消 100 分上限
- EX 硬门控改为软标记（只提示不淘汰）
- 新增 B5 影线质量、B6 EMA 回踩；止损有效性并入 R:R

## [v9.1] — 2026-07-28

- 三层模块架构：骨架（`backend/api` + `frontend`）/ 功能模块 / 模块内部实现
- `opportunities/`、`news/`、`home/` 并列，删除旧 `backend/scoring`、`backend/analysis`

## [v9.0] — 2026-07-28

- 数据源收敛为 OKX 独占（加密）+ Bybit（美股），ThreadPool×5 并发
- 文档大清理，保留 ADR 与设计规格
- Windows 计划任务每日 08:00 生成

## [v8.3] — 2026-07-28

- 结构止损定稿：P1 最近有效结构位，强制不退回非结构止损
- R:R < 1.5 直接拒绝该标的

## [v8.2] — 2026-07-27

- 多源降级链：OKX → CoinGecko → 缓存
- 批量报价，24h 涨跌幅改由 `open24h` 推算

## [v8.1] — 2026-07-27

- 三段止盈（35%@1.5R / 50%结构位 / 15%远目标）+ 保本移损
- SL 与 TP2 跨周期对称配对，取最优 R:R
- 仓位随止损宽度反向缩放

## [v8.0] — 2026-07-26

- S/R 区域重构：交互周期（接近→接触→反应→尊重）替代 K 线重叠
- 区域翻转、多周期融合、ATR 定宽、僵尸区域淘汰

## [v7.2] — 2026-07-26

- 市场结构判定加严（≥2 组摆动 + 主导率 ≥60%）
- 引入 regime 检测、成本调整后 R:R、24h 缓存、HTML 导出

## [v7.1] — 2026-07-25

- 17 项指标 + 多周期加权 + 16 种交易类型 + 软门控

## [v7.0] — 2026-07-25

- 前端模块化：侧边栏 + 首页 / 新闻 / 交易机会三模块

## [v6.x] — 2026-07-24 及更早

- 单文件脚本起步：CoinGecko 抓取 + RSI/EMA 筛选 + HTML 日报
