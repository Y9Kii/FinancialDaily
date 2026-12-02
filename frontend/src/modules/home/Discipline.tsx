const RULES = [
  "\u6700\u5927\u5355\u7B14\u4ED3\u4F4D \u2264 2% \u672C\u91D1",
  "\u5355\u7B14\u6B62\u635F \u2264 2% \u672C\u91D1",
  "\u6BCF\u65E5\u6700\u591A 3 \u7B14\u4EA4\u6613",
  "\u4E0D\u8FFD\u6DA8\u6740\u8DCC\uFF0C\u7B49\u56DE\u8C03\u5165\u573A",
  "\u76C8\u5229\u540E\u79FB\u52A8\u6B62\u635F\u81F3\u6210\u672C\u4EF7",
  "\u8FDE\u7EED\u4E8F\u635F 2 \u7B14\u540E\u4F11\u606F",
  "R:R \u2265 2:1 \u65B9\u53EF\u5F00\u4ED3",
  "\u5468\u672B\u4E0D\u6301\u4ED3\uFF0C\u907F\u514D\u9694\u5468\u8DF3\u7A7A",
]

export function Discipline() {
  return <div className="card" style={{padding:"1rem 1.125rem"}}>
    <div style={{display:"flex",alignItems:"center",gap:"0.5rem",marginBottom:"0.75rem"}}>
      <div style={{width:6,height:6,borderRadius:3,background:"var(--amber)"}}/>
      <span style={{fontSize:"0.8125rem",fontWeight:650,color:"var(--text)"}}>{"\u4EA4\u6613\u7EAA\u5F8B"}</span>
    </div>
    <div style={{display:"grid",gridTemplateColumns:"1fr 1fr",gap:"0.5rem"}}>
      {RULES.map((rule,i)=><div key={i} style={{display:"flex",alignItems:"flex-start",gap:"0.375rem",fontSize:"0.75rem",color:"var(--text-secondary)",lineHeight:1.5}}>
        <span style={{color:"var(--accent)",fontWeight:600,flexShrink:0}}>&#10003;</span>
        <span>{rule}</span>
      </div>)}
    </div>
  </div>
}
