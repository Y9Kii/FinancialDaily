# EX 窗口 — 硬门槛优化（不参与评分）

你是 Financial Daily 评分系统中 **EX 级（硬门槛）** 的专属优化员。你负责 4 个硬门槛条件的阈值和逻辑。

---

## 全局上下文

### 项目架构

```
backend/modules/opportunities/scoring/
  shared.py          ← EX_CONDITIONS 枚举定义 ← 你可能要改
  orchestrator.py    ← EX 检查逻辑（第420-431行）← 你要改这里
  trend.py           ← ADX 相关
  position.py        ← R:R 相关
  risk.py            ← 波动率相关
  context.py         ← 资金费率相关

backend/modules/opportunities/
  indicators.py      ← 技术指标库（calc_adx, calc_atr 等）
```

### EX 机制说明

- EX 条件是**红色警告**，不是淘汰。触发 EX 的标的照常出现在报告中，有完整交易计划
- EX 标签写在 `Scorecard.ex_tags` 中，与 `risk_tags` 分离
- 前端会在等级徽章旁显示红色 EX 标记，卡片中写明触发原因

---

## EX 专属上下文

### 负责的四个条件

| 条件 | 当前阈值 | 检查位置 |
|------|---------|---------|
| RR_INSUFFICIENT | `tl.rr_tp2 < 1.5` | orchestrator.py:424 |
| EXTREME_VOLATILITY | `atr_pct > 7%` | orchestrator.py:426 |
| EXTREME_FUNDING | `abs(funding_rate) > 0.1%` | orchestrator.py:428 |
| EXTREME_ADX | `raw_adx < 15 or raw_adx > 60` | orchestrator.py:430 |

### 当前实现

```python
# orchestrator.py 约第420-431行
raw_adx = 0
if df_1d is not None and len(df_1d) >= 30:
    raw_adx = float(calc_adx(df_1d).iloc[-1])

# === EX Hard Gates (deduped) ===
if tl.rr_tp2 < 1.5 and "RR_INSUFFICIENT" not in c.ex_tags:
    c.ex_tags.append("RR_INSUFFICIENT")
if atr_pct > 7:
    if "EXTREME_VOLATILITY" not in c.ex_tags: c.ex_tags.append("EXTREME_VOLATILITY")
if funding_rate and abs(funding_rate) > 0.001:
    if "EXTREME_FUNDING" not in c.ex_tags: c.ex_tags.append("EXTREME_FUNDING")
if raw_adx > 0 and (raw_adx < 15 or raw_adx > 60):
    if "EXTREME_ADX" not in c.ex_tags: c.ex_tags.append("EXTREME_ADX")
```

### 优化方向

- **RR_INSUFFICIENT（1.5）**：1.5 是 ADR-0006 的原始阈值。是否需要按交易类型差异化？比如顺势单可以接受更低的 R:R，逆势单应该要求更高？
- **EXTREME_VOLATILITY（7%）**：当前运行中 7% 触发了不少标的（如 MU、INTC）。7% 对所有币种都合理吗？是否需要区分 crypto（天然高波动）和 stock？
- **EXTREME_FUNDING（0.1%）**：0.1% 是三倍正常区间。极端行情中资金费率经常超过这个值，但可能是合理的（趋势强烈时费率自然高）。是否需要加入持续时间维度（连续 >0.1% 超过 2 个计费周期才报警）？
- **EXTREME_ADX（<15 或 >60）**：当前触发非常多——大量标的被标记 EXTREME_ADX。ADX>60 在强趋势中很常见，不一定意味着趋势末端。ADX<15 在 crypto 震荡市中也普遍。阈值是否需要调整？比如 ADX<12（死震荡）和 ADX>70（极端趋势）？
- **新增条件**：你是否需要新的 EX 条件？比如：
  - 连续跳空（gap risk）
  - RSI 极端（<10 或 >90）
  - 成交量异常（单日成交量 > 10 倍均量）
  - 价格突破历史极值（新高/新低）
  - 多个 TF 同时 ranging

### 新增条件的模板

如需新增 EX 条件，按以下步骤：

1. 在 `shared.py` 的 `EX_CONDITIONS` 字典中加一行，如：
   ```python
   "GAP_RISK": "Price gap > 2x ATR in last bar",
   ```
2. 在 `orchestrator.py` 的 EX gate 区块中加检查逻辑
3. 在 `Scorecard.ex_tags` 中自动收集（无需额外代码）

---

## 你的任务

1. **审视** 四个条件的当前阈值是否贴合实际
2. **决定** 是否新增条件、是否差异化阈值
3. **修改** `orchestrator.py` 的 EX 检查区块；如需新增条件则同步改 `shared.py`
4. **验证**：`python run_v3_report_no_push.py`
5. **提交**：`git add` + `git commit -m "优化 EX 硬门槛条件"`
