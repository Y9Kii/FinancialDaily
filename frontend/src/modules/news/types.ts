import type { NewsItem } from "../../shared/types"
export interface NewsFilterProps { categories: {k:string;l:string}[]; active: string; onChange: (cat:string) => void }
export interface NewsModuleState { category: string; showCount: number }
