import type { IndicatorDetail, TradeLevels, MarketSnapshot, PickItem, NewsItem, ReportData } from "./types"
export { type IndicatorDetail, type TradeLevels, type MarketSnapshot, type PickItem, type NewsItem, type ReportData }

export const fmt = (n:number) => n>=1?`$${n.toLocaleString(undefined,{minimumFractionDigits:2,maximumFractionDigits:2})}`:`$${n.toFixed(6)}`
export const dlCN:Record<string,string>={long:"做多",short:"做空",wait:"观望"}
export const alCN:Record<string,string>={crypto:"加密货币",stock_token:"币股",stock:"美股"}
export function marketLabel(p:{asset_type:string;market?:string}):string{
  if(p.market==="cn")return "A股"
  if(p.market==="us")return "美股"
  if(p.market==="crypto")return "加密"
  return alCN[p.asset_type]||p.asset_type
}
export const slCN:Record<string,string>={positive:"利好",negative:"利空",neutral:""}
export const spring = { type: "spring" as const, stiffness: 100, damping: 20 }
export const fadeIn = { hidden: { opacity: 0, y: 12 }, visible: { opacity: 1, y: 0, transition: { stiffness: 100, damping: 24, type: "spring" as const } } }
export const staggerContainer = { visible: { transition: { staggerChildren: 0.06 } } }
export const GRADE_LABELS: Record<string, {label: string; color: string; cssClass: string}> = {
  SSS: {label: "SSS", color: "linear-gradient(135deg, #c9a84c, #f0d060, #8b6914)", cssClass: "grade-sss"},
  SS:  {label: "SS",  color: "#3fb950", cssClass: "grade-ss"},
  S:   {label: "S",   color: "#2ea043", cssClass: "grade-s"},
  A:   {label: "A",   color: "#d2991d", cssClass: "grade-a"},
  B:   {label: "B",   color: "#f0883e", cssClass: "grade-b"},
}

export const TREND_MODE_CN: Record<string, string> = {
  shun_da_shun_xiao: "顺大顺小",
  shun_da_ni_xiao: "顺大逆小",
  shun_xiao_ni_da: "顺小逆大",
  ni_da_ni_xiao: "逆大逆小",
}

export const ENTRY_MODE_CN: Record<string, string> = {
  da_you_xiao_you: "大右小右",
  da_you_xiao_zuo: "大右小左",
  da_zuo_xiao_you: "大左小右",
  da_zuo_xiao_zuo: "大左小左",
}

export const RISK_TAG_CN: Record<string, string> = {
  RANGING: "震荡市场",
  NO_DIRECTION: "无明确方向",
  EXTREME_VOL: "极端波动",
  POOR_RR: "亏损比不佳",
  MTF_CONFLICT: "多周期冲突",
  OVERCROWDED: "拥挤交易",
  EXCLUDED: "已排除",
  CORR_RISK: "回调风险",
  RANGE_4H: "4H震荡",
}

// === v10.1 EX tags ===
export const EX_TAG_CN: Record<string, string> = {
  RR_INSUFFICIENT: "R:R不足",
  EXTREME_VOLATILITY: "极端波动",
  EXTREME_FUNDING: "费率极端",
  EXTREME_ADX: "ADX极端",
  EXTREME_RSI: "RSI极端",
}

// === v10.1 Tier metadata ===
export const CATEGORY_CN: Record<string, string> = {
  S: "结构核心", A: "高价值辅助", B: "入场确认", C: "仓位调节",
}

export const TIER_COLOR: Record<string, string> = {
  S: "#6c5ce7", A: "#3498db", B: "#3fb950", C: "#8b949e",
}

export const TIER_BG: Record<string, string> = {
  S: "rgba(108,92,231,0.18)", A: "rgba(52,152,219,0.15)", B: "rgba(63,185,80,0.15)", C: "rgba(139,148,158,0.10)",
}

// === v10.1 Indicator label CN ===
export const INDICATOR_LABEL_CN: Record<string, string> = {
  "struct+EMA": "市场结构", "EMA alignment": "EMA排列", "ADX": "ADX趋势",
  "R:R": "R:R比率", "MTF consistency": "多周期一致性", "RSI extreme": "RSI极值",
  "S/R quality": "S/R区域质量", "RSI slope": "RSI斜率", "MACD": "MACD",
  "Distance to S/R": "距S/R距离", "Wick quality": "影线质量", "EMA bounce": "EMA回踩",
  "Volume": "成交量", "Volatility": "波动率", "Correlation": "相关性",
  "Funding rate": "资金费率", "BTC correlation": "BTC相关性", "Fear & Greed": "恐慌贪婪",
}

// === v10.1 Fallback: indicator name → { category, max_score } ===
export const INDICATOR_META: Record<string, { category: string; max_score: number }> = {
  A1_structure:   { category: "S", max_score: 12 },
  A2_ema:         { category: "S", max_score: 10 },
  A3_adx:         { category: "S", max_score: 8 },
  C3_rr:          { category: "S", max_score: 7 },
  C1_sr:          { category: "A", max_score: 8 },
  A4_mtf:         { category: "A", max_score: 5 },
  B2_extreme:     { category: "A", max_score: 7 },
  B1_rsi_slope:   { category: "B", max_score: 8 },
  B3_macd:        { category: "B", max_score: 6 },
  C2_distance:    { category: "B", max_score: 5 },
  B5_wick:        { category: "B", max_score: 8 },
  B6_ema:         { category: "B", max_score: 8 },
  B4_volume:      { category: "C", max_score: 4 },
  D2_vol:         { category: "C", max_score: 4 },
  D3_corr:        { category: "C", max_score: 3 },
  E1_funding:     { category: "C", max_score: 2 },
  E2_btc:         { category: "C", max_score: 2 },
  E3_fg:          { category: "C", max_score: 1 },
}

/** Resolve category and max_score: backend fields first, fallback to INDICATOR_META */
export function resolveIndicatorMeta(d: IndicatorDetail): { category: string; max_score: number } {
  if (d.category && d.max_score != null) return { category: d.category, max_score: d.max_score }
  const fallback = INDICATOR_META[d.name]
  if (fallback) return fallback
  return { category: "C", max_score: 10 }
}

/** Score color gradient for 0-170 range (rarity-based) */
export function scoreGradient(s: number): string {
  if (s >= 90) return "linear-gradient(135deg, #ff0080, #ff8c00, #40e0d0)"
  if (s >= 75) return "#c9a84c"
  if (s >= 60) return "#d4a017"
  if (s >= 40) return "#3fb950"
  if (s >= 20) return "#d2991d"
  return "#484f58"
}

export const UI_CN: Record<string, string> = {
  // Card labels
  entry: "入场", stop: "止损", target: "目标",
  rr: "盈亏比", score: "评分", 
  long: "做多", short: "做空",
  tradePlan: "交易计划",
  tradeLogic: "交易逻辑",
  bearCase: "反向论证",
  invalidation: "失效条件",
  indicators: "评分明细",
  position: "建议仓位",
  noPicks: "无符合条件的标的",
  // Asset types
  crypto: "加密", stock: "美股",
  // Directions
  all: "全部", allGrades: "全部等级",
  // Count
  symbols: "个标的",
  flags: "标签",
  // Modal
  detail: "详情",
  close: "关闭",
  positionPct: "建议仓位",
  rrRequired: "R:R要求",
  // Sections
  marketNews: "市场新闻",
  tradingOpps: "交易机会",
  supplementary: "补充参考",
  viewMore: "查看更多",
  remaining: "剩余",
}
