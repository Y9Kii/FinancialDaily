import { useState } from "react"
import type { PickItem } from "../../shared/types"
import { PickCard } from "./PickCard"

const DIRS = [
  { k: "all", l: "全部" },
  { k: "long", l: "做多" },
  { k: "short", l: "做空" },
]
const GRADES = [
  { k: "all", l: "全部等级" },
  { k: "SSS", l: "SSS" },
  { k: "SS", l: "SS" },
  { k: "S", l: "S" },
  { k: "A", l: "A" },
]

export function PickList({ picks }: { picks: PickItem[] }) {
  const [dirFilter, setDirFilter] = useState("all")
  const [gradeFilter, setGradeFilter] = useState("all")

  const filtered = picks.filter(p => {
    if (dirFilter !== "all" && p.direction !== dirFilter) return false
    if (gradeFilter !== "all" && p.trade_type?.risk_grade !== gradeFilter) return false
    return true
  })

  const hasActiveFilters = dirFilter !== "all" || gradeFilter !== "all"

  return (
    <div>
      <div className="filter-bar">
        {DIRS.map(d => (
          <button key={d.k} className={`filter-btn ${dirFilter === d.k ? "active" : ""}`} onClick={() => setDirFilter(d.k)}>
            {d.l}
          </button>
        ))}
        <span style={{ color: "var(--border)", margin: "0 0.25rem" }}>|</span>
        {GRADES.map(g => (
          <button key={g.k} className={`filter-btn ${gradeFilter === g.k ? "active" : ""}`} onClick={() => setGradeFilter(g.k)}>
            {g.l}
          </button>
        ))}
        {hasActiveFilters && (
          <span style={{ fontSize: "0.625rem", color: "var(--text-muted)", marginLeft: "0.5rem" }}>
            {filtered.length}/{picks.length} 个标的
          </span>
        )}
      </div>

      {filtered.length === 0 ? (
        <div className="card" style={{ textAlign: "center", color: "var(--text-secondary)", padding: "2.5rem" }}>
          {"无符合条件的标的"}
        </div>
      ) : (
        <div className="picks-grid">
          {filtered.map(p => (
            <PickCard key={p.symbol} pick={p} def={p.rank <= 3} />
          ))}
        </div>
      )}
    </div>
  )
}
