import { useState, useEffect, createContext, useContext } from "react"
import { motion } from "framer-motion"
import type { ReportData } from "./shared/types"
import { ErrorBoundary } from "./shared/ErrorBoundary"
import { Skeleton } from "./shared/Skeleton"
import { MODULES } from "./modules/registry"

const ReportContext = createContext<ReportData | null>(null)
export const useReport = () => useContext(ReportContext)

const spring = { type: "spring" as const, stiffness: 120, damping: 22 }


const IconMap: Record<string, JSX.Element> = {
  Home: <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M3 9l9-7 9 7v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/><polyline points="9 22 9 12 15 12 15 22"/></svg>,
  Newspaper: <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M4 22h16a2 2 0 0 0 2-2V4a2 2 0 0 0-2-2H8a2 2 0 0 0-2 2v16a2 2 0 0 1-2 2Zm0 0a2 2 0 0 1-2-2v-9c0-1.1.9-2 2-2h2"/><path d="M18 14h-8"/><path d="M15 18h-5"/><path d="M10 6h8v4h-8z"/></svg>,
  TrendingUp: <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><polyline points="23 6 13.5 15.5 8.5 10.5 1 18"/><polyline points="17 6 23 6 23 12"/></svg>,
}
function Sidebar({ active, collapsed, onSelect, onToggle }: {
  active: string; collapsed: boolean; onSelect: (id: string) => void; onToggle: () => void
}) {
  return <motion.aside
    animate={{ width: collapsed ? 48 : 200 }}
    transition={spring}
    style={{
      height: "100vh", position: "sticky", top: 0, left: 0,
      background: "var(--card)", borderRight: "1px solid var(--border)",
      display: "flex", flexDirection: "column", zIndex: 10,
      overflow: "hidden", flexShrink: 0
    }}>
    {/* Brand */}
    <div style={{
      padding: collapsed ? "0.75rem 0" : "0.75rem 1rem",
      borderBottom: "1px solid var(--border)", textAlign: collapsed ? "center" : "left"
    }}>
      {collapsed
        ? <span style={{ fontSize: "1rem", fontWeight: 700, color: "var(--accent)" }}>FD</span>
        : <span style={{ fontSize: "0.875rem", fontWeight: 700, color: "var(--text)", letterSpacing: "-0.01em" }}>Financial Daily</span>}
    </div>

    {/* Nav items */}
    <nav style={{ flex: 1, padding: "0.5rem" }}>
      {MODULES.sort((a,b)=>a.order-b.order).map(m => {
        const isActive = m.id === active
        return <button key={m.id}
          onClick={() => onSelect(m.id)}
          title={collapsed ? m.name : ""}
          style={{
            width: "100%", display: "flex", alignItems: "center", gap: "0.625rem",
            padding: collapsed ? "0.5rem 0" : "0.5rem 0.75rem",
            marginBottom: "0.25rem",
            border: "none", borderRadius: "0.5rem",
            background: isActive ? "rgba(63,185,80,0.1)" : "transparent",
            color: isActive ? "var(--accent)" : "var(--text-secondary)",
            cursor: "pointer", fontSize: "0.8125rem", fontWeight: 550,
            justifyContent: collapsed ? "center" : "flex-start",
            transition: "background 0.15s"
          }}
          onMouseEnter={e => { if (!isActive) (e.target as HTMLElement).style.background = "rgba(255,255,255,0.03)" }}
          onMouseLeave={e => { if (!isActive) (e.target as HTMLElement).style.background = "transparent" }}
        >
          <span style={{ fontSize: "1rem", width: 20, textAlign: "center", flexShrink: 0 }}>
            {IconMap[m.icon] || <span style={{fontSize:"1rem"}}>&#9679;</span>}
          </span>
          {!collapsed && <span style={{ whiteSpace: "nowrap" }}>{m.name}</span>}
        </button>
      })}
    </nav>

    {/* Toggle */}
    <button onClick={onToggle}
      style={{
        padding: "0.625rem", border: "none", borderTop: "1px solid var(--border)",
        background: "transparent", color: "var(--text-muted)", cursor: "pointer",
        fontSize: "0.875rem", display: "flex", justifyContent: "center"
      }} title={collapsed ? "\u5C55\u5F00\u4FA7\u8FB9\u680F" : "\u6536\u8D77\u4FA7\u8FB9\u680F"}>
      <svg width="14" height="14" viewBox="0 0 14 14" fill="none" style={{ transform: collapsed ? "rotate(180deg)" : "none", transition: "transform 0.2s" }}>
        <path d="M9 3L5 7l4 4" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round"/>
      </svg>
    </button>
  </motion.aside>
}

export default function App() {
  const [report, setReport] = useState<ReportData | null>(null)
  const [loading, setLoading] = useState(true)
  const [err, setErr] = useState<string | null>(null)
  // 支持 ?m=home|news|opportunities 深链，刷新后停留在当前模块
  const [activeModule, setActiveModule] = useState(() =>
    new URLSearchParams(window.location.search).get("m") || "home"
  )
  const [sidebarOpen, setSidebarOpen] = useState(true)

  const selectModule = (id: string) => {
    setActiveModule(id)
    const url = new URL(window.location.href)
    url.searchParams.set("m", id)
    window.history.replaceState(null, "", url)
  }

  useEffect(() => {
    // Cache-bust: add timestamp to prevent browser from serving stale response
    const url = `/api/report?_t=${Date.now()}`
    fetch(url, { cache: "no-store", headers: { "Cache-Control": "no-cache" } })
      .then(r => r.ok ? r.json() : Promise.reject("No report"))
      .then((d: ReportData) => { setReport(d); setLoading(false) })
      .catch((e) => { console.error("Report fetch failed:", e); setErr("\u6682\u65E0\u6570\u636E"); setLoading(false) })
  }, [])

  if (loading) return <div style={{ padding: "3rem 0" }}><Skeleton h="2rem"/><Skeleton h="1rem" w="60%"/><div style={{ marginTop: "2rem" }}><Skeleton h="4rem"/><Skeleton h="4rem"/><Skeleton h="4rem"/></div></div>
  if (err || !report) return <div style={{ textAlign: "center", padding: "4rem 1rem", color: "var(--text-secondary)", fontSize: "0.9375rem", fontWeight: 500 }}>{err || "\u6682\u65E0\u6570\u636E"}</div>

  const ActiveComponent = MODULES.find(m => m.id === activeModule)?.component

  return <ErrorBoundary>
    <ReportContext.Provider value={report}>
      <div style={{ display: "flex", minHeight: "100vh" }}>
        <Sidebar active={activeModule} collapsed={!sidebarOpen} onSelect={selectModule} onToggle={() => setSidebarOpen(!sidebarOpen)} />
        <main style={{ flex: 1, padding: "0 1.5rem 2rem", minWidth: 0, overflowY: "auto" }}>
          {ActiveComponent && <ActiveComponent report={report} />}
          <div style={{ textAlign: "center", padding: "2rem 0 0.5rem", fontSize: "0.6875rem", color: "var(--text-muted)", borderTop: "1px solid var(--border)", marginTop: "2rem", fontWeight: 450 }}>
            Financial Daily {"\u81EA\u52A8\u751F\u6210 \u4EC5\u4F9B\u4EA4\u6613\u53C2\u8003 \u4E0D\u6784\u6210\u6295\u8D44\u5EFA\u8BAE"}
          </div>
        </main>
      </div>
    </ReportContext.Provider>
  </ErrorBoundary>
}


