# 技能库使用指南

> 来源：`C:\Users\14117\.codex\skills`（35 个技能 + 2 个技能包）
> 本文件只回答一件事：**这个项目里，什么活该用哪个技能、怎么用。**

---

## 一、按场景选技能

| 场景 | 首选技能 | 用法 |
|---|---|---|
| 前端 UI/UX 优化 | `design-taste-frontend` | 先定三个变量（DESIGN_VARIANCE=8 / MOTION_INTENSITY=6 / VISUAL_DENSITY=4），再改组件；交付前跑 pre-flight（`min-h-[100dvh]`、移动端单列、动画只用 transform/opacity） |
| Markdown 文档写作 | `think-deep` → `writing-plans` | 先用六段式（提炼/追问/拓展/风险/行动/优先级）搭骨架；要落地执行就转 `writing-plans` |
| 代码审查 | `code-review` | 两轴：Standards（仓库规范 + Fowler 坏味道）与 Spec（是否符合需求）；两轴分开报，禁止合并排序 |
| 调试报错 | `systematic-debugging` | 四阶段：完整读错误 → 稳定复现 → 单假设验证 → 先写红测试再修；**未定位根因不许提修复** |
| 写实施计划 | `writing-plans` | 假设读者零上下文；每步 2–5 分钟；必写 Files / Interfaces；禁止 TBD |
| 安全审查 | `security-best-practices` | 单独开，不和普通 review 混；输出按严重度排序 |
| 交易策略/回测 | `trading-strategy-review` | 查过拟合、前视偏差、幸存者偏差、PBO/DSR |
| 仓位与风险 | `risk-management-review` | 波动、回撤、VaR/ES、Kelly、压力测试 |
| 市场状态/指标 | `trading-skills/regime-detection`、`custom-indicators` | 与本项目 `detect_market_state` 直接相关 |
| 交付前确认 | `verification-before-completion` | 声称"完成"前必须跑命令并引用输出 |

---

## 二、本项目最该用的 5 个

### 1. `code-review` —— 两轴审查
1. 固定基点：`git rev-parse <point>` 确认有效，`git diff <point>...HEAD` 取三点 diff
2. Standards 轴 = 仓库规范（本项目即 `AGENTS.md`）+ Fowler 12 条坏味道
3. Spec 轴 = `docs/specs/` 里的设计文档
4. 两轴各起一个子代理并行，汇总时**并列展示、不跨轴排序**

### 2. `systematic-debugging` —— 定位而不是猜
- 先读完整个堆栈，再稳定复现
- 多组件系统（抓取→评分→API→前端）逐层记录「进什么、出什么」
- 一次只验证一个假设；连续 3 次失败就停，判定为架构问题
- 修复前先写一个能变红的测试

### 3. `design-taste-frontend` —— 反"AI 味"
- 禁用 Inter、禁纯黑 `#000`、禁紫蓝渐变、最多 1 个强调色
- 禁居中 Hero、禁三等分卡片；移动端 `<768px` 一律单列
- 状态必须齐：skeleton / empty / inline error / `:active` 位移
- 只动画 `transform` 与 `opacity`

### 4. `writing-plans` —— 计划要能直接执行
- 每个任务写清 `Files:`（精确路径）与 `Interfaces:`（函数名、参数、返回类型）
- 每步是一个 2–5 分钟动作，用 `- [ ]` 勾选
- 禁止 `TBD`、"适当处理错误"、"类似 Task N"

### 5. `verification-before-completion` —— 不许口头完成
- 每条"已完成"后面必须跟一条可复现的命令与输出

---

## 三、与本项目无关（可忽略）

- `temp-agiprolabs` 整包（Solana / DEX / MEV / 税务）
- `notion-*`（除非需求文档真在 Notion）
- `figma-implement-design`（当前没有 Figma 源文件）
- `stingray`（策略研究发布，不做实盘执行）

## 四、条件触发

| 技能 | 何时用 |
|---|---|
| `trading-strategy-review` | 改动回测/评分权重、要验证策略是否过拟合时 |
| `risk-management-review` | 改仓位模型、组合风控时 |
| `security-best-practices` | 用户明确要求安全审查时 |
| `self-refine-reflection` | 长报告需要多轮打磨时 |
| `using-git-worktrees` | 要并行开发两个互不干扰的功能时 |

---

## 五、调用方式

Codex 环境会自动发现这些技能；在其他环境（如本 DSH 会话）里，直接读对应 `SKILL.md` 并按其流程执行：

```
C:\Users\14117\.codex\skills\<skill-name>\SKILL.md
```
