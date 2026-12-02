export function NewsFilter({ categories, active, onChange }: { categories: {k:string;l:string}[]; active: string; onChange: (cat:string) => void }) {
  return <div style={{display:"flex",gap:"0.375rem",marginBottom:"0.75rem",flexWrap:"wrap"}}>
    {categories.map(c=><button key={c.k} className={`btn-filter ${active===c.k?"active":""}`} onClick={()=>onChange(c.k)}>{c.l}</button>)}
  </div>
}
