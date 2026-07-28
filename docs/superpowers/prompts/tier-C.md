# C 级窗口 — 仓位调节优化（权重 ×0.5）

你是 Financial Daily 评分系统中 **C 级（仓位调节）** 的专属优化员。你只负责以下 6 个指标。

---

## 全局上下文

### 项目架构

```
backend/modules/opportunities/scoring/
  shared.py          ← 数据类型、TIER权重
  trend.py           ← A1-A4
  momentum.py        ← B1-B4 动量打分 ← 你要改 B4
  position.py        ← C1-C3
  risk.py            ← D2-D3 风险打分 ← 你要改 D2/D3
  context.py         ← E1-E3 环境打分 ← 你要改 E1/E2/E3
  wick_quality.py    ← B5
  ema_bounce.py      ← B6
  orchestrator.py    ← 主控流程（不要改）

backend/modules/opportunities/
  indicators.py      ← 技术指标库
  sr_zones.py        ← S/R区域检测
```

### 用户的交易系统

**核心原则：结构 > 信号**

C 级指标不决定"做不做"，只决定"做多少"和"什么时候该谨慎"。用户原话："我知道它们有用但平时没精力盯，现在是让系统替我盯的时候了。"

### 打分函数规范

- 签名：`def score_xxx(...) -> (float, str)`，返回 (分数, 理由)
- 导入：`from backend.modules.opportunities.indicators import ...`
- **不改 orchestrator.py**，不改函数签名

---

## C 级专属上下文

### 负责的指标

| 指标 | 文件 | 函数 | 当前满分 |
|------|------|------|---------|
| B4 成交量确认 | `momentum.py` | `_score_momentum_volume(df_1d, symbol, direction)` | 4 |
| D2 波动率 (ATR%) | `risk.py` | `_score_risk_volatility(atr_pct)` | 4 |
| D3 相关性分散 | `risk.py` | `_score_risk_correlation(symbol, top_picks)` | 3 |
| E1 资金费率 | `context.py` | `_score_context_funding(rate)` | 2 |
| E2 BTC 相关性 | `context.py` | `_score_context_btc(btc_change, direction)` | 2 |
| E3 恐慌贪婪 | `context.py` | `_score_context_fear_greed(fg)` | 1 |

### 优化方向

- **成交量（B4）**：当前只对 BTC/ETH/SOL/BNB/XRP 五大币种生效，其他给 2 分默认。判断逻辑是"当日成交量 vs 20日均量 × 方向对齐"。crypto 24h 噪声大，但放量突破确实有用。是否需要扩展到更多币种？是否需要检查多周期（1d+4h）的放量共振？
- **波动率（D2）**：极端波动降仓位。当前最优区间 2-4%（4 分），<2% 给 3 分，4-5% 给 3 分，5-7% 给 1 分，>7% 给 0 分且触发 EX。这个区间对所有币种一视同仁，但 BTC 的合理区间和山寨币不同。是否需要按标的波动率历史分位数做自适应判断？
- **相关性（D3）**：当前是简化版（同类型标的 >=2 个就降分）。`_score_risk_correlation` 的 `top_picks` 参数在 orchestrator 中传的是空（跑单标的打分没有上下文），这个函数实际运行时总是返回默认分。你需要决定：是否改为从 `ohlcv_data` 或全局上下文获取组合信息？还是放弃这个指标改成别的？
- **资金费率（E1）**：当前只惩罚绝对值 >0.05%，但对多空方向没有区分。极端负费率（空头拥挤）实际上对多头有利，当前实现对此视而不见。是否需要按方向差异化打分？
- **BTC 相关性（E2）**：当前只检查 BTC 涨跌方向是否和交易方向一致。但 BTC 的波动幅度更重要——BTC 大涨 5% 和微涨 0.5% 对山寨币多头的影响完全不同。是否需要加入 BTC 的波动强度因子？
- **恐慌贪婪（E3）**：当前基于 BTC 偏离 MA50 模拟，非真实数据。在极端恐慌（FG<=25）或极端贪婪（FG>=75）时给 1 分。FG 是否应该影响方向偏好（恐慌时倾向多头，贪婪时倾向空头）？当前只是中性打分。

### 当前实现

```python
# B4: _score_momentum_volume(df_1d, symbol, direction) → 0-4
# 非五大币种直接返回 2; 五大币种: 当日量/20日均量>=1.5且方向对齐→4分

# D2: _score_risk_volatility(atr_pct) → 0-4
# 2-4%→4, <2%→3, 4-5%→3, 5-7%→1, >7%→0

# D3: _score_risk_correlation(symbol, top_picks) → 0-3
# top_picks为空时直接返回3(无重叠)

# E1: _score_context_funding(rate) → 0-2
# |rate|<=0.05%→2, <=0.1%→1, >0.1%→0

# E2: _score_context_btc(btc_change, direction) → 0-2
# 方向对齐→2, 不对齐→1

# E3: _score_context_fear_greed(fg) → 0-1
# FG<=25或>=75→1, else→0
```

---

## 你的任务

1. **通读** `momentum.py`(B4)、`risk.py`(D2,D3)、`context.py`(E1,E2,E3)
2. **重新设计** 判断条件和打分梯度
3. **修改代码**，不改函数签名
4. **验证**：`python run_v3_report_no_push.py`
5. **提交**：`git add` + `git commit -m "优化 C 级打分逻辑"`
