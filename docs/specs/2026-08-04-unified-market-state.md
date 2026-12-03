# 统一方向+趋势判断系统 — 设计规格

> 2026-08-04 | 基于 regime-detection skill 方法论 | 四象限五维度

---

## 一、目标

将当前分散的两个函数合并为一个统一的诊断函数：

| 当前 | 问题 |
|------|------|
| `detect_direction(df)` — 三信号投票判方向 | 只判方向，不知趋势强度和波动率 |
| `detect_regime(df)` — ADX+EMA判趋势/震荡 | 滞后，标准与方向判断矛盾，transitional无用 |

统一后一次调用输出全部诊断，下游 orchestrator 不再拼凑信息。

---

## 二、五个输出维度

| 维度 | 值 | 用途 |
|------|-----|------|
| **方向** | `long` / `short` / `wait` | 决定做多还是做空 |
| **趋势强度** | ADX 六档: 0-8 | 决定仓位在基准上的加成 |
| **波动率水平** | `low` / `normal` / `high` | 决定仓位折扣 |
| **象限** | 四象限标签 | 决定策略和基准仓位 |
| **确认度** | 三信号投票数: 0/1/2/3 | 方向可信度 |

---

## 三、计算逻辑

### 3.1 方向 — 三信号投票

沿用已实现的 `detect_direction` 逻辑：

```
信号1 突破: 价格突破近20日区间 + 收盘在bar的70%以上 → +1
信号2 趋势: EMA20斜率方向 + 价格在EMA20上方/下方 → +1  
信号3 结构: HH/HL摆动点对 → +1

≥2票=确认方向, 1票=弱方向, 0票=查4h回退
```

输出: `long` / `short` / `wait`

### 3.2 趋势强度 — ADX 六档

沿用当前 A3 打分标准（用户确认不变）：

| ADX | 档位 | 标签 | 仓位加成 |
|-----|:--:|------|:--:|
| ≥50 | 6 | 极强 | +25% |
| ≥40 | 5 | 强 | +15% |
| ≥30 | 4 | 中等偏强 | 0% |
| ≥25 | 3 | 中等 | -10% |
| ≥20 | 2 | 弱 | -25% |
| <20 | 1 | 极弱 | -50% |

### 3.3 波动率水平 — ATR 百分位

计算当前日线 ATR 在近 100 日 ATR 历史中的百分位排名。

| 百分位 | 标签 | 仓位折扣 |
|:--:|------|:--:|
| < 30% | low | 0% |
| 30-70% | normal | -20% |
| > 70% | high | -50% |

解读：高高波 = 颠簸大，同样方向置信度下应该减仓。低波 = 安静，紧止损有效。

### 3.4 象限 — 四象限交叉

```
              低波(<30%)        正常波(30-70%)      高波(>70%)
趋势(ADX≥20)  🟢 低波趋势       🟢 正常波趋势       🟡 高波趋势
              满仓趋势跟踪       标准趋势跟踪        半仓动量
              基准: 1.0x        基准: 0.85x         基准: 0.5x

震荡(ADX<20)  🔵 低波震荡       🔵 正常波震荡       🔴 高波震荡
              均值回归(后续实现)  均值回归(后续实现)   减仓或不做
              基准: 0.75x       基准: 0.6x          基准: 0.25x
```

**趋势象限**（ADX ≥ 20）：做趋势跟踪。仓位 = 基准 × ADX档位加成 × 波动率折扣。

**震荡象限**（ADX < 20）：当前暂做趋势跟踪但大幅减仓。后续实现均值回归策略后切换。

### 3.5 确认度 — 投票数

直接沿用三信号投票结果。

| 票数 | 含义 | 仓位影响 |
|:--:|------|:--:|
| 3 | 全信号确认 | 无影响 |
| 2 | 两信号确认 | 无影响 |
| 1 | 单信号/弱方向 | × 0.7 |
| 0 | 4h回退 | × 0.5 + SHORT_TERM标签 |

---

## 四、最终仓位公式

```
最终仓位 = 象限基准 × ADX档位加成 × 波动率折扣 × 确认度折扣
```

示例: 低波趋势, ADX=35, 正常波, 2票确认
```
= 1.0 × 1.0 × 0.8 × 1.0 = 0.8x
```

示例: 高波趋势, ADX=45, 高波, 1票
```
= 0.5 × 1.15 × 0.5 × 0.7 = 0.2x
```

示例: 正常波震荡, ADX=15, 正常波, 2票
```
= 0.6 × 0.5 × 0.8 × 1.0 = 0.24x
```

---

## 五、实现方案

### 5.1 新函数

在 `indicators.py` 新增 `detect_market_state(df, lookback_range=20, lookback_atr=100)`：

```python
def detect_market_state(df, lookback_range=20, lookback_atr=100):
    """Unified market state detection.
    
    Returns: {
        "direction": "long"/"short"/"wait",
        "trend_strength": 1-6,        # ADX tier
        "adx_value": float,             # raw ADX
        "volatility": "low"/"normal"/"high",
        "atr_percentile": float,        # 0-1
        "quadrant": "low_vol_trend"/"high_vol_trend"/"low_vol_range"/"high_vol_range",
        "confidence": 0-3,             # number of votes
        "source": str,                  # which signals voted
        "details": str,                 # human-readable
        "position_mult": float,         # recommended position multiplier
    }
    """
```

### 5.2 orchestrator 改动

1. 删除 `detect_regime` 的三 TF 调用和 `ranging_count` 仓位折扣
2. 对 1d 调用 `detect_market_state` → 获取方向+象限+仓位系数
3. 如果 1d 方向为 wait，对 4h 调用 `detect_market_state` → 回退
4. `detect_market_state` 返回的 `position_mult` 直接应用到 `tt.position_pct`
5. 象限信息写入 `cycle_label` 展示

### 5.3 保留不变的

- `check_ema_alignment` — 仍然用于 A2 打分
- `check_market_structure` — 仍然用于 A1 打分
- `detect_regime` — 暂时保留但不再被 orchestrator 调用（后续清理）
- 三信号突破/趋势/结构的具体检测阈值

---

## 六、与当前系统的差异

| 维度 | 当前 | 统一后 |
|------|------|--------|
| 方向判断 | `detect_direction` | 并入统一函数 |
| 趋势/震荡 | `detect_regime` ×3 TF | 并入统一函数，删 transitional |
| 波动率水平 | 无（仅 D2 绝对值） | ATR 百分位排名 |
| 仓位计算 | ranging_count 打折扣 | 象限基准 × ADX × 波动率 × 确认度 |
| 输出格式 | 两个函数各返回不同格式 | 一个 dict 包含全部 |
| 震荡策略 | 无 | 占位，后续实现均值回归 |
