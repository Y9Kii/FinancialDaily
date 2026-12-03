import { useState } from "react"
import { motion, AnimatePresence } from "framer-motion"
import type { IndicatorDetail } from "../../shared/types"
import { translateCN } from "../../shared/translate"
import { resolveIndicatorMeta, INDICATOR_LABEL_CN, TIER_COLOR, TIER_BG } from "../../shared/format"

export function IndicatorRow({ d }: { d: IndicatorDetail }) {
  const [exp, setExp] = useState(false)
  const { category, max_score } = resolveIndicatorMeta(d)
  const pct = Math.min(100, (d.score / max_score) * 100)
  const barColor = pct >= 80 ? "var(--accent)" : pct >= 50 ? "var(--amber)" : "var(--text-muted)"
  const tierColor = TIER_COLOR[category] || "var(--text-muted)"
  const tierBg = TIER_BG[category] || "rgba(139,148,158,0.1)"
  const label = INDICATOR_LABEL_CN[d.label] || d.label

  return (
    <div style={{ padding: "0.375rem 0", borderBottom: "1px solid var(--border)", cursor: "pointer" }} onClick={() => setExp(!exp)}>
      <div style={{ display: "flex", alignItems: "center", gap: "0.5rem" }}>
        {/* Tier badge */}
        <span style={{
          display: "inline-flex", alignItems: "center", justifyContent: "center",
          fontWeight: 700, fontSize: "0.5625rem", minWidth: 18, height: 18,
          borderRadius: 3, fontFamily: "Geist Mono, monospace", flexShrink: 0,
          background: tierBg, color: tierColor,
        }}>{category}</span>
        <span style={{ fontSize: "0.75rem", fontWeight: 550, minWidth: "5rem", color: "var(--text-secondary)" }}>{label}</span>
        <div style={{ flex: 1, height: 4, background: "#21262d", borderRadius: 2, overflow: "hidden" }}>
          <div style={{ width: `${pct}%`, height: "100%", background: barColor, borderRadius: 2 }} />
        </div>
        <span style={{
          fontSize: "0.75rem", fontWeight: 700, fontFamily: "Geist Mono, monospace",
          color: barColor, minWidth: "3.5rem", textAlign: "right",
        }}>{d.score}/{max_score}</span>
      </div>
      <AnimatePresence>
        {exp && (
          <motion.div
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: "auto", opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            transition={{ duration: 0.2 }}
            style={{ overflow: "hidden", fontSize: "0.6875rem", color: "var(--text-muted)", paddingLeft: "6rem", paddingTop: "0.25rem", lineHeight: 1.5 }}
          >
            {translateCN(d.rationale)}
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  )
}
