import type { TradeLevels } from "../types"
import { fmt } from "../format"

interface TPBarProps {
  tl: TradeLevels
  large?: boolean
}

export function TPBar({ tl, large }: TPBarProps) {
  if (!tl || !tl.entry_price) return null

  const tp1r = tl.partial_tp1_ratio || 0.35
  const tp3r = 0.15
  const tp2r = Math.max(0, 1 - tp1r - tp3r)

  const rr = (Math.abs((tl.partial_tp2 || tl.take_profit) - tl.entry_price) /
    Math.abs(tl.entry_price - tl.stop_loss)).toFixed(1)

  return (
    <div className={`tp-bar-wrap${large ? " tp-bar-large" : ""}`}>
      <div className="tp-bar">
        <div className="tp-seg-tp1" style={{ width: `${tp1r * 100}%` }} />
        {tp2r > 0 && <div className="tp-seg-tp2" style={{ width: `${tp2r * 100}%` }} />}
        <div className="tp-seg-tp3" style={{ width: `${tp3r * 100}%` }} />
      </div>
      <div className="tp-bar-labels">
        <span className="tp-bar-label">TP1 {(tp1r * 100).toFixed(0)}% {fmt(tl.partial_tp1!)}</span>
        {tp2r > 0 && tl.partial_tp2 && (
          <span className="tp-bar-label">TP2 {(tp2r * 100).toFixed(0)}% {fmt(tl.partial_tp2)}</span>
        )}
        <span className="tp-bar-label">TP3 {(tp3r * 100).toFixed(0)}% {fmt(tl.take_profit)}</span>
      </div>
      <div className="tp-bar-footer">
        <span>
          盈亏比 <span className="tp-bar-rr">{rr}:1</span>
        </span>
        {tl.move_stop_to_entry && (
          <span className="tp-bar-move-sl">TP1后止损移至成本价</span>
        )}
      </div>
    </div>
  )
}
