// === v6.2 interfaces (from App.tsx) ===
export interface IndicatorDetail { name:string; label:string; score:number; rationale:string; category?:string; max_score?:number }
export interface TradeLevels { entry_price:number; stop_loss:number; take_profit:number; entry_cycle:string; entry_rationale:string; stop_rationale:string; target_rationale:string; partial_tp_enabled?:boolean; partial_tp1?:number; partial_tp1_ratio?:number; partial_tp1_rationale?:string; partial_tp2?:number; partial_tp2_ratio?:number; move_stop_to_entry?:boolean }
export interface MarketSnapshot { btc_price:number; btc_change_24h:number; eth_price:number; eth_change_24h:number; fear_greed_index:number }
export interface PickItem { rank:number; symbol:string; asset_type:string; market?:string; gate_pass?:boolean; price:number; change_24h:number; score:number; direction:string; cycle_label?:string; rsi:Record<string,number|null>; ema_alignment:Record<string,string>; atr_pct:number; has_divergence:string; signals:string[]; warnings:string[]; risk_tags?:string[]; ex_tags?:string[]; trade_type?:TradeTypeInfo; score_raw?:number; trade_logic?:string; bear_case?:string; invalidation?:string; details?:IndicatorDetail[]; trade_levels?:TradeLevels }
export interface NewsItem { title:string; source:string; url:string; published:string; summary:string; category:string; sentiment:string; credibility?:number }
export interface ReportData { date:string; market_snapshot:MarketSnapshot; news:NewsItem[]; picks:PickItem[]; trend_picks?:PickItem[]; range_picks?:PickItem[]; supplementary:string[] }

// === v7.0 module system ===
export interface ModuleProps { report: ReportData }
export interface ModuleSpec { id:string; name:string; icon:string; component: React.ComponentType<ModuleProps>; order:number }

// === v7.1 new types ===
export interface TradeTypeInfo {
  trend_mode: string
  entry_mode: string
  risk_grade: string
  position_pct: number
  rr_multiplier: number
}
