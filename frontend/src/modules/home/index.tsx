import type { ModuleProps } from "../../shared/types"
import { Discipline } from "./Discipline"
import { MarketSentiment } from "./MarketSentiment"

export function HomeModule({ report }: ModuleProps) {
  const ms = report.market_snapshot
  const btcUp = ms.btc_change_24h >= 0; const ethUp = ms.eth_change_24h >= 0
  const d = new Date(report.date); const wd=["\u5468\u65E5","\u5468\u4E00","\u5468\u4E8C","\u5468\u4E09","\u5468\u56DB","\u5468\u4E94","\u5468\u516D"]
  const display = `${d.getFullYear()}\u5E74${d.getMonth()+1}\u6708${d.getDate()}\u65E5\u00B7 ${wd[d.getDay()]}`

  return <>
    <div style={{display:"flex",justifyContent:"space-between",alignItems:"end",marginBottom:"1rem"}}>
      <div>
        <h1 style={{fontSize:"1.75rem",fontWeight:700,letterSpacing:"-0.025em",color:"var(--text)",lineHeight:1.1,margin:0}}>Financial Daily</h1>
        <p style={{fontSize:"0.75rem",color:"var(--text-secondary)",marginTop:"0.125rem",fontWeight:450}}>{"\u52A0\u5BC6\u8D27\u5E01 \u7F8E\u80A1\u65E5\u62A5"}</p>
      </div>
      <span style={{fontSize:"0.8125rem",color:"var(--text-secondary)",fontWeight:550,fontFamily:"Geist Mono,monospace"}}>{display}</span>
    </div>
    <div style={{display:"flex",gap:"1.5rem",padding:"0.75rem 1rem",fontSize:"0.8125rem",fontWeight:550,background:"var(--card)",borderRadius:999,border:"1px solid var(--border)",marginBottom:"1.25rem",overflow:"hidden"}}>
      <span>BTC <span style={{color:btcUp?"var(--accent)":"var(--red)",fontFamily:"Geist Mono,monospace"}}>${ms.btc_price.toLocaleString()} {btcUp?"+":""}{ms.btc_change_24h.toFixed(1)}%</span></span>
      <span style={{color:"var(--border)"}}>|</span>
      <span>ETH <span style={{color:ethUp?"var(--accent)":"var(--red)",fontFamily:"Geist Mono,monospace"}}>${ms.eth_price.toLocaleString()} {ethUp?"+":""}{ms.eth_change_24h.toFixed(1)}%</span></span>
    </div>
    <div className="home-grid">
      <MarketSentiment picks={report.picks} snapshot={ms} />
      <Discipline />
    </div>
    {report.supplementary.length > 0 && <>
      <div className="section-header" style={{marginTop:"1.25rem"}}><span className="section-dot red"/><span className="section-label">{"\u8865\u5145\u53C2\u8003"}</span></div>
      <div style={{fontSize:"0.8125rem",color:"var(--text-secondary)"}}>
        {report.supplementary.map((s,i)=><div key={i} className="divider" style={{padding:"0.5rem 0",margin:0}}><span style={{color:"var(--accent)",fontWeight:600,marginRight:"0.5rem"}}>&rsaquo;</span>{s}</div>)}
      </div>
    </>}
  </>
}