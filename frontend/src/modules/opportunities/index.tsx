import { useMemo, useState } from "react"
import type { ModuleProps, PickItem } from "../../shared/types"
import { PickList } from "./PickList"

const MARKETS = [
  { k: "all", l: "全部市场" },
  { k: "crypto", l: "加密" },
  { k: "us", l: "美股" },
  { k: "cn", l: "A 股" },
]

const POOLS = [
  { k: "all", l: "全部池" },
  { k: "trend", l: "趋势" },
  { k: "range", l: "震荡" },
]

function marketOf(p: PickItem): string {
  if (p.market) return p.market
  return p.asset_type === "stock" ? "us" : "crypto"
}

function initialMarket(): string {
  const v = new URLSearchParams(window.location.search).get("mk")
  return v && ["all", "crypto", "us", "cn"].includes(v) ? v : "all"
}

export function OpportunitiesModule({ report }: ModuleProps) {
  const [market, setMarket] = useState(initialMarket)
  const [pool, setPool] = useState("all")
  const [strictOnly, setStrictOnly] = useState(false)

  const base: PickItem[] =
    pool === "trend" ? (report.trend_picks ?? []) :
    pool === "range" ? (report.range_picks ?? []) :
    report.picks

  const picks = useMemo(() => {
    let out = market === "all" ? base : base.filter((p) => marketOf(p) === market)
    if (strictOnly) out = out.filter((p) => p.gate_pass)
    return out
  }, [base, market, strictOnly])

  const strictCount = useMemo(() => {
    const src = market === "all" ? base : base.filter((p) => marketOf(p) === market)
    return src.filter((p) => p.gate_pass).length
  }, [base, market])

  const marketCount = (k: string) =>
    k === "all" ? base.length : base.filter((p) => marketOf(p) === k).length

  const poolCount = (k: string) => {
    const src = k === "trend" ? report.trend_picks ?? [] : k === "range" ? report.range_picks ?? [] : report.picks
    return market === "all" ? src.length : src.filter((p) => marketOf(p) === market).length
  }

  return (
    <div>
      <div className="section-header">
        <span className="section-dot amber" />
        <span className="section-label">交易机会</span>
        <span style={{ marginLeft: "auto", fontSize: "0.6875rem", color: "var(--text-muted)" }}>
          {picks.length} 个标的
        </span>
      </div>

      <div className="filter-bar">
        {MARKETS.map((m) => (
          <button
            key={m.k}
            className={`filter-btn ${market === m.k ? "active" : ""}`}
            onClick={() => setMarket(m.k)}
            title={`${marketCount(m.k)} 个`}
          >
            {m.l}
            <span style={{ opacity: 0.55, marginLeft: 4, fontSize: "0.625rem" }}>{marketCount(m.k)}</span>
          </button>
        ))}
        <span style={{ color: "var(--border)", margin: "0 0.25rem" }}>|</span>
        {POOLS.map((p) => (
          <button
            key={p.k}
            className={`filter-btn ${pool === p.k ? "active" : ""}`}
            onClick={() => setPool(p.k)}
            title={`${poolCount(p.k)} 个`}
          >
            {p.l}
          </button>
        ))}
        <span style={{ color: "var(--border)", margin: "0 0.25rem" }}>|</span>
        <button
          className={`filter-btn ${strictOnly ? "active" : ""}`}
          onClick={() => setStrictOnly((v) => !v)}
          title="精选：结构得分 ≥10 且 ADX 得分 ≥6。强趋势行情可能跑输全量池"
        >
          仅看精选 {strictCount}
        </button>
      </div>

      {picks.length === 0 ? (
        <div className="card" style={{ textAlign: "center", color: "var(--text-secondary)", padding: "2.5rem" }}>
          {strictOnly
            ? "今天没有通过精选门槛的标的——这是正常现象，强趋势行情里常见"
            : market === "cn"
            ? "A 股数据源尚未接入，敬请期待"
            : "该筛选条件下暂无标的"}
        </div>
      ) : (
        <PickList picks={picks} />
      )}
    </div>
  )
}
