import { useState } from "react"
import { motion, AnimatePresence } from "framer-motion"
import type { NewsItem } from "../../shared/types"
import { slCN } from "../../shared/format"

const fadeIn = { hidden: { opacity: 0, y: 12 }, visible: { opacity: 1, y: 0, transition: { stiffness: 100, damping: 24, type: "spring" as const } } }

export function NewsCard({item}:{item:NewsItem}){
  const [exp,setExp]=useState(false)
  const sc:Record<string,string>={positive:"var(--accent)",negative:"var(--red)",neutral:"var(--text-muted)"}
  const credColors=["","#8b949e","#58a6ff","#3fb950"]
  const credLabels=["","","可信","权威"]
  const handleClick=(e:React.MouseEvent)=>{if(item.url){e.stopPropagation();window.open(item.url,"_blank")}}
  return <motion.div variants={fadeIn} className="card" style={{padding:"0.875rem 1rem",cursor:"pointer",borderLeft:`3px solid ${sc[item.sentiment]||"var(--border)"}`,borderRadius:"0 var(--radius) var(--radius) 0"}} onClick={()=>setExp(!exp)}>
    <div style={{fontSize:"0.875rem",fontWeight:550,lineHeight:1.5,letterSpacing:"-0.01em"}}>{item.title}</div>
    <div style={{fontSize:"0.6875rem",color:"var(--text-muted)",display:"flex",gap:"0.625rem",alignItems:"center",marginTop:"0.25rem"}}>
      <span style={{fontWeight:500,cursor:item.url?"pointer":"default"}} onClick={handleClick}>{item.source}</span>
      {item.credibility&&item.credibility>=2&&<span style={{fontSize:"0.5625rem",padding:"0 4px",borderRadius:2,background:credColors[item.credibility]+"22",color:credColors[item.credibility],fontWeight:600}}>{credLabels[item.credibility]}</span>}
      {item.published&&<span>{item.published.slice(0,10)}</span>}
      {slCN[item.sentiment]&&<span className={`tag tag-${item.sentiment}`} style={{display:"flex",alignItems:"center",gap:"0.25rem"}}><span style={{width:6,height:6,borderRadius:"50%",background:item.sentiment==="positive"?"var(--accent)":item.sentiment==="negative"?"var(--red)":"var(--text-muted)"}}/>{slCN[item.sentiment]}</span>}
    </div>
    <AnimatePresence>{exp&&item.summary&&<motion.div initial={{height:0,opacity:0}} animate={{height:"auto",opacity:1}} exit={{height:0,opacity:0}} transition={{duration:0.2}} style={{overflow:"hidden",fontSize:"0.75rem",color:"var(--text-secondary)",marginTop:"0.5rem",lineHeight:1.6}}>{item.summary}</motion.div>}</AnimatePresence>
  </motion.div>
}
