# 交易机会模块 UI 改造设计

> 2026-07-28 | 设计阶段 | 对应 FRONTEND_UPDATE.md v10.0
> **状态: 已实现 (2026-07-29)**

## 概述

交易机会模块（`frontend/src/modules/opportunities/`）的 PickCard 卡片和 DetailModal 详情弹窗需要适配评分引擎 v10.0 的变更，同时优化信息架构。

## 一、卡片区域 (PickCard)

### 1.1 等级徽章 + EX 角标

- 等级沿用 SSS/SS/S/A/B 体系，不做修改
- EX 标的（`ex_tags` 非空）在等级徽章旁追加琥珀色 `[EX]` 角标
- risk_tags 红色小标签保留，继续展示（如 "震荡市场"、"回调风险"）

### 1.2 三段止盈进度条

- 替代当前四列等宽网格（入场/止损/目标/盈亏比）
- 水平分段色块，宽度对应仓位比例：

```
[====TP1 35%====|=====TP2 50%=====|==TP3 15%==]
    $1.04           $1.01          $1.45
          盈亏比 3.3:1   止损移至成本价
```

- 数据来源：`trade_levels.partial_tp1` / `partial_tp2` / `take_profit`，比例从 `partial_tp1_ratio` 读取
- TP2 比例 = `1 - partial_tp1_ratio - 0.15`（TP3 固定 15%），若无 TP2 则视为 0
- 颜色：TP1 琥珀 → TP2 渐变 → TP3 绿色
- 进度条下方标注盈亏比（TP2 vs SL）和"止损移至成本价"（若 `move_stop_to_entry` 为 true）

### 1.3 分数颜色阈值

- 评分范围 0-100+，调整颜色映射以适配新范围

## 二、详情弹窗 (DetailModal)

### 2.1 Tab 精简

原来 4 个 tab → 改为 3 个：

| Tab | 标签 | 内容 |
|-----|------|------|
| 交易计划 | 交易计划 | 复用卡片同款 TP 进度条（更大尺寸），去掉原始理由文字 |
| 分析逻辑 | 分析逻辑 | S→A→B→C 层级平铺结论 + 底部独立风险区块 |
| 评分明细 | 评分明细 | 指标列表 + 层级徽章颜色区分 |

### 2.2 分析逻辑 tab 结构

平铺布局，一页到底。每个层级提炼为一段结论，不再展示原始分数和冗长描述：

```
S 级指标 → 结论句（如：日线多头结构确立，均线多头排列，趋势明确）
A 级指标 → 结论句（如：ADX=12 趋势偏弱，多周期方向一致）
B 级指标 → 结论句（如：RSI中性，成交量偏低，影线质量一般）
C 级指标 → 结论句（如：入场价在支阻区内，目标以ATR倍数计算）
---
⚠ 风险提示
· 趋势强度不足，可能陷入震荡
· RSI未到极端区域，更好入场点可能在更深处
```

**数据合成方式**：
- 按 `details[].name` 前缀字母（A/B/C/D/E）分组
- 每组提取所有指标的 `rationale`，合并提炼为 1-2 句中文结论
- 风险区块取自 `bear_case` 字段，按行拆分为要点列表
- 不依赖后端改动，纯前端合成

- 每层默认展开显示结论，可折叠查看该层级下的指标明细
- 风险区块来自 `bear_case` 字段，解析为要点列表

### 2.3 交易计划 tab

- 可视化元素与卡片上的 TP 进度条完全一致，仅尺寸放大适配弹窗
- 不再展示 rationale 文字（入场理由/止损理由/目标理由等）

## 三、中文全覆盖

### 3.1 risk_tags 翻译补充

| 英文 | 中文 |
|------|------|
| CORR_RISK | 回调风险 |
| RANGE_4H | 4H震荡 |

### 3.2 ex_tags 翻译新增

| 英文 | 中文 |
|------|------|
| EXTREME_ADX | ADX极端 |
| EXTREME_VOLATILITY | 波动极端 |
| RR_INSUFFICIENT | 盈亏比不足 |

### 3.3 指标名汉化

所有 `IndicatorDetail.label` 中未翻译的英文名统一汉化，如：
- "BTC correlation" → "BTC相关性"
- "EMA alignment" → "EMA排列"
- "Wick quality" → "影线质量"
- 等

已有的 `translateCN()` 部分匹配逻辑继续工作，新增未覆盖的映射。

## 四、组件拆分

### 4.1 新增共享组件

- `shared/components/TPBar.tsx` — 三段止盈进度条，卡片和弹窗共用
- 接收 `TradeLevels`，输出可视化进度条

### 4.2 修改文件清单

| 文件 | 改动 |
|------|------|
| `shared/types.ts` | PickItem 新增 `ex_tags?: string[]`；TradeLevels 新增 `partial_tp2_ratio` |
| `shared/format.ts` | RISK_TAG_CN 扩展、新增 EX_TAG_CN、INDICATOR_CN |
| `shared/translate.ts` | translateCN 新增映射 |
| `shared/components/TPBar.tsx` | 新建 |
| `shared/components/TradePanel.tsx` | 精简或替换为 TPBar |
| `shared/components/IndicatorRow.tsx` | 层级徽章颜色 |
| `modules/opportunities/PickCard.tsx` | 卡片：EX角标 + TP进度条 + 分数阈值 |
| `modules/opportunities/DetailModal` | （内嵌在 PickCard.tsx）tab 合并 + 分析逻辑重构 |
| `index.css` | TPBar 样式、EX 角标样式 |

## 五、不变项

- 不修改后端 API 或数据格式
- 不修改 App.tsx 的数据管道
- 不修改 news 模块和 home 模块
- 不修改现有卡片的暗色玻璃拟态设计语言
