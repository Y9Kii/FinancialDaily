import type { PickItem, MarketSnapshot } from "../../shared/types"
import type { SentimentData } from "./types"

function analyzeSentiment(picks: PickItem[], ms: MarketSnapshot): SentimentData {
  const longPicks = picks.filter(p=>p.direction==="long")
  const shortPicks = picks.filter(p=>p.direction==="short")
  const longAvg = longPicks.length>0 ? longPicks.reduce((s,p)=>s+p.score,0)/longPicks.length : 0
  const shortAvg = shortPicks.length>0 ? shortPicks.reduce((s,p)=>s+p.score,0)/shortPicks.length : 0

  let direction: string; let directionLabel: string; let directionColor: string
  if (longPicks.length > shortPicks.length * 1.5 || longAvg > shortAvg + 0.5) {
    direction="long"; directionLabel="\u504F\u591A"; directionColor="var(--accent)"
  } else if (shortPicks.length > longPicks.length * 1.5 || shortAvg > longAvg + 0.5) {
    direction="short"; directionLabel="\u504F\u7A7A"; directionColor="var(--red)"
  } else {
    direction="neutral"; directionLabel="\u4E2D\u6027"; directionColor="var(--amber)"
  }

  const highScore = picks.filter(p=>p.score>=5.5).length
  let opportunityLevel: string
  if (highScore>=5) opportunityLevel="\u4E30\u5BCC"
  else if (highScore>=2) opportunityLevel="\u4E00\u822C"
  else opportunityLevel="\u7A00\u5C11"

  const atrs = picks.map(p=>p.atr_pct).filter(a=>a>0)
  const medATR = atrs.length>0 ? atrs.sort((a,b)=>a-b)[Math.floor(atrs.length/2)] : 0
  let volatilityLevel: string
  if (medATR>5) volatilityLevel="\u504F\u9AD8"
  else if (medATR>3) volatilityLevel="\u6B63\u5E38"
  else volatilityLevel="\u504F\u4F4E"

  const btcTrend = ms.btc_change_24h > 2 ? "\u5F3A\u52BF\u4E0A\u6DA8" : ms.btc_change_24h > 0 ? "\u6E29\u548C\u4E0A\u6DA8" : ms.btc_change_24h > -2 ? "\u5FAE\u8DCC" : "\u660E\u663E\u4E0B\u8DCC"

  return { direction, directionLabel, directionColor, opportunityLevel, opportunityCount: highScore, volatilityLevel, volatilityMedian: medATR, btcChange: ms.btc_change_24h, btcTrend }
}

export function MarketSentiment({ picks, snapshot }: { picks: PickItem[]; snapshot: MarketSnapshot }) {
  const s = analyzeSentiment(picks, snapshot)
  return <div className="card" style={{padding:"1rem 1.125rem"}}>
    <div style={{display:"flex",alignItems:"center",gap:"0.5rem",marginBottom:"0.75rem"}}>
      <div style={{width:6,height:6,borderRadius:3,background:"var(--accent)"}}/>
      <span style={{fontSize:"0.8125rem",fontWeight:650,color:"var(--text)"}}>{"\u5E02\u573A\u73AF\u5883\u7814\u5224"}</span>
    </div>
    <div style={{display:"grid",gridTemplateColumns:"1fr 1fr",gap:"0.625rem"}}>
      <SentimentItem label="\u5E02\u573A\u65B9\u5411" value={s.directionLabel} color={s.directionColor} />
      <SentimentItem label="\u4EA4\u6613\u673A\u4F1A" value={`${s.opportunityLevel} (${s.opportunityCount}\u4E2A)`} color={s.opportunityCount>=5?"var(--accent)":s.opportunityCount>=2?"var(--amber)":"var(--text-muted)"} />
      <SentimentItem label="\u6CE2\u52A8\u7387\u6C34\u5E73" value={`${s.volatilityLevel} (${s.volatilityMedian.toFixed(1)}%)`} color={s.volatilityMedian>5?"var(--red)":s.volatilityMedian>3?"var(--amber)":"var(--accent)"} />
      <SentimentItem label="BTC \u8D8B\u52BF" value={`${s.btcTrend} (${s.btcChange>=0?"+":""}${s.btcChange.toFixed(1)}%)`} color={s.btcChange>=0?"var(--accent)":"var(--red)"} />
      <SentimentItem label="\u6050\u60E7\u8D2A\u5A6A" value={snapshot.fear_greed_index.toString()} color={snapshot.fear_greed_index>=60?"var(--accent)":snapshot.fear_greed_index>=35?"var(--amber)":"var(--red)"} span={2} />
    </div>
  </div>
}

function SentimentItem({ label, value, color, span }: { label:string; value:string; color:string; span?:number }) {
  return <div style={{gridColumn:span?`span ${span}`:"",background:"rgba(255,255,255,0.02)",borderRadius:"0.5rem",padding:"0.5rem 0.625rem"}}>
    <div style={{fontSize:"0.625rem",color:"var(--text-muted)",marginBottom:2}}>{label}</div>
    <div style={{fontSize:"0.8125rem",fontWeight:650,color,fontFamily:"Geist Mono,monospace"}}>{value}</div>
  </div>
}
