import { useState, useMemo } from "react"
import { motion, AnimatePresence } from "framer-motion"
import type { PickItem, IndicatorDetail } from "../../shared/types"
import { fmt, alCN, scoreGradient } from "../../shared/format"
import {
  TREND_MODE_CN, ENTRY_MODE_CN, RISK_TAG_CN, EX_TAG_CN,
  CATEGORY_CN, INDICATOR_LABEL_CN, resolveIndicatorMeta, TIER_COLOR, TIER_BG,
} from "../../shared/format"
import { TPBar } from "../../shared/components/TPBar"
import { IndicatorRow } from "../../shared/components/IndicatorRow"
import { translateCN } from "../../shared/translate"

const spring = { type: "spring" as const, stiffness: 130, damping: 24 }

// ===== Detail Modal =====
function DetailModal({ pick, onClose }: { pick: PickItem; onClose: () => void }) {
  const [tab, setTab] = useState<"plan" | "logic" | "indicators">("plan")
  const TABS = [
    { k: "plan" as const, l: "交易计划" },
    { k: "logic" as const, l: "分析逻辑" },
    { k: "indicators" as const, l: "评分明细" },
  ]

  return (
    <motion.div className="modal-overlay" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} onClick={onClose}>
      <motion.div className="modal-content" initial={{ scale: 0.95, y: 20 }} animate={{ scale: 1, y: 0 }} exit={{ scale: 0.95, y: 20 }} transition={spring} onClick={e => e.stopPropagation()}>
        <button className="modal-close" onClick={onClose}>&#10005;</button>

        {/* Header */}
        <div style={{ display: "flex", alignItems: "center", gap: "0.5rem", marginBottom: "0.5rem", flexWrap: "wrap" }}>
          <span className={`grade-badge grade-badge-${pick.trade_type?.risk_grade || "B"}`}>
            {pick.trade_type?.risk_grade || "?"}
          </span>
          {pick.ex_tags && pick.ex_tags.map((t, i) => (
            <span key={i} className="tag tag-ex">{EX_TAG_CN[t] || t}</span>
          ))}
          <span style={{ fontSize: "1.125rem", fontWeight: 700 }}>{pick.symbol}</span>
          <span className={`tag ${pick.direction === "long" ? "tag-positive" : "tag-negative"}`} style={{ fontSize: "0.625rem" }}>
            {pick.direction === "long" ? "做多" : "做空"}
          </span>
          {pick.trade_type && (
            <span style={{ fontSize: "0.625rem", color: "var(--text-muted)" }}>
              {(TREND_MODE_CN[pick.trade_type.trend_mode] || pick.trade_type.trend_mode) + " · " + (ENTRY_MODE_CN[pick.trade_type.entry_mode] || pick.trade_type.entry_mode)}
            </span>
          )}
        </div>

        {/* Risk tags (yellow/orange secondary, collapsible) */}
        {pick.risk_tags && pick.risk_tags.length > 0 && (
          <RiskTagsRow tags={pick.risk_tags} />
        )}

        {/* Tabs */}
        <div style={{ display: "flex", gap: "0.25rem", marginBottom: "0.75rem", borderBottom: "1px solid var(--border)", paddingBottom: "0.5rem" }}>
          {TABS.map(t => (
            <button key={t.k} onClick={() => setTab(t.k)}
              style={{
                padding: "0.25rem 0.625rem", borderRadius: 6, border: "none",
                background: tab === t.k ? "rgba(255,255,255,0.08)" : "transparent",
                color: tab === t.k ? "var(--text)" : "var(--text-secondary)",
                cursor: "pointer", fontSize: "0.6875rem", fontWeight: 600,
              }}>
              {t.l}
            </button>
          ))}
        </div>

        {/* Tab content */}
        <AnimatePresence mode="wait">
          <motion.div key={tab} initial={{ opacity: 0, y: 6 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -6 }} transition={{ duration: 0.15 }}>
            {tab === "plan" && <TradePlanTab pick={pick} />}
            {tab === "logic" && <AnalysisLogicTab pick={pick} />}
            {tab === "indicators" && <IndicatorsTab pick={pick} />}
          </motion.div>
        </AnimatePresence>
      </motion.div>
    </motion.div>
  )
}

// ===== Risk Tags Row (collapsible) =====
function RiskTagsRow({ tags }: { tags: string[] }) {
  const [show, setShow] = useState(false)
  return (
    <div style={{ marginBottom: "0.5rem" }}>
      <span
        className="tag tag-risk"
        style={{ fontSize: "0.625rem", cursor: "pointer", userSelect: "none" }}
        onClick={() => setShow(!show)}
      >
        ⚠ 风险提示 ({tags.length})
      </span>
      {show && (
        <div style={{ display: "flex", flexWrap: "wrap", gap: "0.25rem", marginTop: "0.25rem" }}>
          {tags.map((t, i) => (
            <span key={i} className="tag tag-risk">{RISK_TAG_CN[t] || t}</span>
          ))}
        </div>
      )}
    </div>
  )
}

// ===== Trade Plan Tab =====
function TradePlanTab({ pick }: { pick: PickItem }) {
  const tl = pick.trade_levels
  if (!tl) return <div style={{ color: "var(--text-muted)", fontSize: "0.75rem" }}>暂无交易计划</div>

  return (
    <div>
      <TPBar tl={tl} large />
      {pick.invalidation && (
        <div style={{ marginTop: "0.75rem", padding: "0.5rem 0.625rem", background: "rgba(248,81,73,0.04)", borderRadius: 8, borderLeft: "3px solid var(--red)" }}>
          <div style={{ fontSize: "0.625rem", color: "var(--red)", fontWeight: 600, marginBottom: "0.25rem" }}>失效条件</div>
          <div style={{ fontSize: "0.6875rem", color: "var(--text-secondary)", lineHeight: 1.5 }}>{pick.invalidation}</div>
        </div>
      )}
      {pick.trade_type && pick.trade_type.position_pct > 0 && (
        <div style={{ marginTop: "0.5rem", fontSize: "0.6875rem", color: "var(--text-secondary)" }}>
          建议仓位: <strong style={{ color: "var(--accent)", fontFamily: "Geist Mono,monospace" }}>{pick.trade_type.position_pct}%</strong>
        </div>
      )}
    </div>
  )
}

// ===== Analysis Logic Tab =====
function AnalysisLogicTab({ pick }: { pick: PickItem }) {
  if (!pick.details || pick.details.length === 0) {
    return <div style={{ color: "var(--text-muted)", fontSize: "0.75rem" }}>暂无分析数据</div>
  }

  // Group by category
  const groups: Record<string, IndicatorDetail[]> = {}
  pick.details.forEach(d => {
    const { category } = resolveIndicatorMeta(d)
    if (!groups[category]) groups[category] = []
    groups[category].push(d)
  })

  const order = ["S", "A", "B", "C"]

  return (
    <div>
      {order.map(cat => {
        const details = groups[cat]
        if (!details || details.length === 0) return null

        const labels = details.map(d => INDICATOR_LABEL_CN[d.label] || d.label).join("、")
        const summary = details.map(d => translateCN(d.rationale)).filter(Boolean).join("。")

        return <TierBlock key={cat} cat={cat} labels={labels} summary={summary} details={details} />
      })}

      {/* Risk / bear case block */}
      {pick.bear_case && (
        <div style={{ marginTop: "1rem", padding: "0.625rem 0.75rem", background: "rgba(248,81,73,0.04)", borderRadius: 8, borderLeft: "3px solid var(--red)" }}>
          <div style={{ fontSize: "0.6875rem", color: "var(--red)", fontWeight: 600, marginBottom: "0.375rem" }}>反向论证 — 以下情况可能导致交易失败</div>
          {pick.bear_case.split("\n").filter(l => l.trim()).map((line, i) => (
            <div key={i} style={{ fontSize: "0.6875rem", color: "var(--text-secondary)", lineHeight: 1.6, paddingLeft: "0.5rem" }}>
              • {line.trim()}
            </div>
          ))}
        </div>
      )}
    </div>
  )
}

function TierBlock({ cat, labels, summary, details }: {
  cat: string; labels: string; summary: string; details: IndicatorDetail[]
}) {
  const [exp, setExp] = useState(false)
  const tierColor = TIER_COLOR[cat] || "var(--text-muted)"
  const tierBg = TIER_BG[cat] || "rgba(139,148,158,0.1)"

  return (
    <div style={{ marginBottom: "0.75rem" }}>
      <div
        onClick={() => setExp(!exp)}
        style={{ display: "flex", alignItems: "center", gap: "0.5rem", marginBottom: "0.375rem", cursor: "pointer", userSelect: "none" }}
      >
        <span style={{
          display: "inline-flex", alignItems: "center", justifyContent: "center",
          fontWeight: 800, fontSize: "0.6875rem", width: 22, height: 22,
          borderRadius: 4, fontFamily: "Geist Mono, monospace", flexShrink: 0,
          background: tierBg, color: tierColor,
          boxShadow: cat === "S" ? "0 0 6px rgba(108,92,231,0.25)" : undefined,
        }}>{cat}</span>
        <span style={{ fontSize: "0.6875rem", color: "var(--text-muted)", fontWeight: 550 }}>{CATEGORY_CN[cat] || cat}</span>
        <span style={{ fontSize: "0.625rem", color: "var(--text-muted)" }}>— {labels}</span>
      </div>
      <div style={{ fontSize: "0.75rem", color: "var(--text)", lineHeight: 1.7 }}>{summary}</div>
      {exp && (
        <div style={{ marginTop: "0.375rem", padding: "0.5rem 0.625rem", background: "rgba(255,255,255,0.02)", borderRadius: 8 }}>
          {details.map(d => {
            const { max_score } = resolveIndicatorMeta(d)
            const pct = Math.round(d.score / max_score * 100)
            const sc = pct >= 80 ? "var(--accent)" : pct >= 50 ? "var(--amber)" : "var(--text-muted)"
            return (
              <div key={d.name} style={{ display: "flex", alignItems: "center", gap: "0.5rem", padding: "0.25rem 0", borderBottom: "1px solid var(--border)" }}>
                <span style={{ fontFamily: "Geist Mono,monospace", fontSize: "0.625rem", fontWeight: 700, minWidth: "3.5rem", color: sc }}>
                  {d.score}/{max_score} ({pct}%)
                </span>
                <span style={{ fontSize: "0.6875rem", flex: 1 }}>{INDICATOR_LABEL_CN[d.label] || d.label}</span>
              </div>
            )
          })}
        </div>
      )}
    </div>
  )
}

// ===== Indicators Tab (sorted by completion ratio) =====
function IndicatorsTab({ pick }: { pick: PickItem }) {
  const sorted = useMemo(() => {
    if (!pick.details) return []
    return [...pick.details].sort((a, b) => {
      const ma = resolveIndicatorMeta(a)
      const mb = resolveIndicatorMeta(b)
      const ra = a.score / ma.max_score
      const rb = b.score / mb.max_score
      if (rb !== ra) return rb - ra
      return b.score - a.score
    })
  }, [pick.details])

  if (!sorted.length) return <div style={{ color: "var(--text-muted)", fontSize: "0.75rem" }}>暂无评分数据</div>

  return (
    <div>
      {sorted.map(d => <IndicatorRow key={d.name} d={d} />)}
    </div>
  )
}

// ===== PickCard (card) =====
export function PickCard({ pick }: { pick: PickItem; def: boolean }) {
  const [showModal, setShowModal] = useState(false)
  const grade = pick.trade_type?.risk_grade || "B"
  const tl = pick.trade_levels
  const hasEX = !!(pick.ex_tags && pick.ex_tags.length > 0)
  const hasRisk = !!(pick.risk_tags && pick.risk_tags.length > 0)
  const scoreColor = scoreGradient(pick.score)
  const rc = ["var(--amber)", "#8b949e", "#6e7681"]

  return (
    <>
      <motion.div
        layout
        className={`card card-${grade}`}
        style={{ marginBottom: "0.5rem" }}
        initial={{ opacity: 0, y: 8 }}
        animate={{ opacity: 1, y: 0 }}
        transition={spring}
        onClick={() => setShowModal(true)}
      >
        <div className="pick-compact">
          <span className="pick-rank" style={{ color: rc[pick.rank - 1] || "var(--text-muted)" }}>
            #{pick.rank}
          </span>
          <div style={{ minWidth: 0 }}>
            <div style={{ display: "flex", alignItems: "center", gap: "0.375rem", flexWrap: "wrap" }}>
              <span className="pick-symbol">{pick.symbol}</span>
              <span className={`grade-badge grade-badge-${grade}`}>{grade}</span>
              {hasEX && <span className="ex-badge">EX</span>}
              {hasRisk && (
                <span className="tag tag-risk" style={{ fontSize: "0.5625rem" }}>
                  {pick.risk_tags!.length}个风险
                </span>
              )}
            </div>
            <div className="pick-meta">
              {alCN[pick.asset_type] || pick.asset_type}
              {" · "}
              {pick.direction === "long" ? "做多" : "做空"}
              {" · "}
              {pick.trade_type ? (TREND_MODE_CN[pick.trade_type.trend_mode] || pick.trade_type.trend_mode) : ""}
            </div>
          </div>
          <div className="pick-score">
            <div className="pick-score-val" style={{
              background: scoreColor,
              WebkitBackgroundClip: "text",
              WebkitTextFillColor: "transparent",
              backgroundClip: "text",
            }}>
              {pick.score.toFixed(0)}
            </div>
            <div className="pick-score-label">评分</div>
          </div>
        </div>

        {tl && <TPBar tl={tl} />}
      </motion.div>

      <AnimatePresence>
        {showModal && <DetailModal pick={pick} onClose={() => setShowModal(false)} />}
      </AnimatePresence>
    </>
  )
}
