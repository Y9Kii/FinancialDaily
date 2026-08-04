# 多周期市场状态诊断系统 — 设计规格

> 2026-08-04 | 基于 regime-detection skill + 三周期嵌套体系

---

## 一、目标

将当前单一 1d 诊断扩展为三层次五周期诊断：

```
层次1 — 环境层 (1d + 4h)     → 决定方向和大局
层次2 — 交易层 (1h)           → 调止损松紧和入场时机
层次3 — 入场层 (15m + 5m)     → 叠加 buff（不做方向判断）
```

每层独立运行 `detect_market_state`，各输出各的诊断。层次之间不合成综合结论——orchestrator 按规则组合使用。

---

## 二、环境层 (1d + 4h)

### 2.1 1d 诊断

完整运行 `detect_market_state(df_1d)`，输出全部五个维度。

### 2.2 4h 诊断

完整运行 `detect_market_state(df_4h)`，输出全部五个维度。

### 2.3 环境层结论规则

| 1d 方向 | 4h 方向 | 采用方向 | 仓位调整 | 标签 |
|---------|---------|---------|---------|------|
| long | long | long | 正常 | — |
| short | short | short | 正常 | — |
| long | short | long | ×0.7 | DISAGREEMENT |
| short | long | short | ×0.7 | DISAGREEMENT |
| long | wait | long | 正常 | — |
| short | wait | short | 正常 | — |
| wait | long | long | ×0.5 | SHORT_TERM |
| wait | short | short | ×0.5 | SHORT_TERM |
| wait | wait | wait | — | NO_DIRECTION |

> 1d 有方向 + 4h 相反 → 以 1d 为准（大周期说了算），但打折仓位
> 1d 无方向 + 4h 有方向 → 采用 4h（短期机会），轻仓 + SHORT_TERM 标签
> 双 wait → NO_DIRECTION

### 2.4 波动率/趋势强度冲突

1d 和 4h 的 quadrant 可能不同（如 1d=低波趋势空，4h=正常波趋势多）。这不是"谁对谁错"的问题——大周期安静、小周期已经在动是常见现象（可能正在酝酿突破）。

两种冲突不阻止交易，但调整参数：

- **波动率冲突**（1d=低波，4h=高波）：用 4h 的波动率来调止损和仓位。因为实际入场是在较短时间框架上——4h 在颠簸，你的止损就应该按颠簸的标准设。
- **象限冲突**（1d=趋势，4h=震荡）：用 1d 的 ADX 来定仓位，但用 4h 的波动率来定止损宽度。大方向按趋势做，但短期噪音需要宽止损来吸收。

---

## 三、交易层 (1h)

### 3.1 1h 诊断

完整运行 `detect_market_state(df_1h)`，输出全部五个维度。

### 3.2 用途

| 1h 诊断信息 | 控制什么 |
|------------|---------|
| **趋势强度 (ADX)** | 调止损松紧：ADX>30 → 止损可收紧（趋势有力，不易被震出）；ADX<20 → 止损放宽（方向对但力道不够） |
| **波动率** | 调入场时机：高波 → 等更深回调再入（更安全的入场点）；低波 → 可以追得近一点 |
| **direction vs 环境层方向** | 方向一致 → 正常；不一致 → 加 CONFLICT 标记，仓位 ×0.8 |

1h 的 direction 不决定大方向——方向已在环境层决定。1h 只负责"在已定的方向上找最好的位置"。

### 3.3 现有 1h 用途保留

当前 orchestrator 里 1h 的已有功能全部保留：
- RSI 判断入场时机（等回调 vs 立刻进）
- EMA21 入场价格优化
- P1 结构止损的摆动点检测
- TP1/TP2/TP3 结构目标检测

新加的 1h 诊断与这些功能是互补关系，不是替代关系。

---

## 四、入场层 (15m + 5m)

### 4.1 设计原则

入场层不看方向。方向已在环境层决定，交易层已确定入场时机。入场层只做一件事：**叠加 buff**。

### 4.2 15m

保持当前功能：影线质量、EMA 回踩、RSI 斜率。

加一项：RSI 斜率（B1）已经用 15m 数据（当前权重最高），不需要额外诊断。

### 4.3 5m

当前完全未使用，后续单独讨论。本次设计不涉及。

---

## 五、orchestrator 集成流程

```python
def score_symbol(...):
    # === 环境层 ===
    env_1d = detect_market_state(df_1d)
    env_4h = detect_market_state(df_4h)
    
    direction = resolve_environment_direction(env_1d, env_4h)
    if direction == "wait":  return NO_DIRECTION
    
    # === 交易层 ===
    trade_1h = detect_market_state(df_1h)
    stop_adj = compute_stop_adjustment(trade_1h)
    entry_adj = compute_entry_adjustment(trade_1h, env_4h)
    
    # === 现有逻辑继续 ===
    # 交易类型分类
    # 入场时机判断（结合 entry_adj）
    # 止损止盈（结合 stop_adj）
    # 19指标打分
```

---

## 六、新增函数清单

| 函数 | 位置 | 作用 |
|------|------|------|
| `resolve_environment_direction(env_1d, env_4h)` | orchestrator.py | 根据 1d/4h 冲突规则定方向+仓位折扣 |
| `compute_stop_adjustment(trade_1h)` | orchestrator.py | 根据 1h ADX 调止损松紧 |
| `compute_entry_adjustment(trade_1h, env_4h)` | orchestrator.py | 根据 1h 波动率调入场时机 |

不需要新增 `detect_market_state` 之外的 indicators.py 函数——统一诊断函数已经可以处理任意 TF。

---

## 七、与当前系统的差异

| 维度 | 当前 | 统一后 |
|------|------|--------|
| 方向判断 | 仅 1d 三信号投票 | 1d + 4h 各自诊断，冲突规则决议 |
| 趋势/震荡 | 无（删了 detect_regime） | 1d/4h/1h 各有 quadrant |
| 波动率 | 仅 1d ATR 百分位 | 1d/4h/1h 各有独立波动率诊断 |
| 交易层 | 仅入场时机 RSI+EMA | +1h ADX 止损调整 + 1h 波动率入场调整 |
| 入场层 | 15m buff | 不变 |

---

## 八、实施顺序

| 顺序 | 改动 | 文件 |
|:--:|------|------|
| 1 | 环境层: 加 4h 诊断 + resolve 函数 | orchestrator.py |
| 2 | 交易层: 加 1h 诊断 + stop/entry 调整函数 | orchestrator.py |
| 3 | 验证 | run_v3_report_no_push.py |
