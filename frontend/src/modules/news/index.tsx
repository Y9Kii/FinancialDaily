import { useState, useCallback } from "react"
import { motion } from "framer-motion"
import type { ModuleProps, NewsItem } from "../../shared/types"
import { staggerContainer } from "../../shared/format"
import { NewsCard } from "./NewsCard"
import { NewsFilter } from "./NewsFilter"

const CATS = [
  { k: "all", l: "全部" },
  { k: "crypto", l: "加密货币" },
  { k: "macro", l: "宏观" },
  { k: "regulation", l: "监管" },
  { k: "earnings", l: "财报" },
  { k: "general", l: "综合" },
]

export function NewsModule({ report }: ModuleProps) {
  const [newsCat, setNewsCat] = useState("all")
  const [newsShow, setNewsShow] = useState(5)
  const [liveNews, setLiveNews] = useState<NewsItem[] | null>(null)
  const [refreshing, setRefreshing] = useState(false)

  const news = liveNews ?? report.news
  const filteredNews = newsCat === "all"
    ? news
    : news.filter((n) => n.category === newsCat)

  const handleRefresh = useCallback(async () => {
    setRefreshing(true)
    try {
      const res = await fetch("/api/news/live?top_n=15")
      if (res.ok) {
        const data = await res.json()
        setLiveNews(data.news)
      }
    } catch {
      // Silently fail, keep showing cached news
    } finally {
      setRefreshing(false)
    }
  }, [])

  return (
    <>
      <div className="section-header">
        <span className="section-dot green" />
        <span className="section-label">市场新闻</span>
        <button
          onClick={handleRefresh}
          disabled={refreshing}
          style={{
            marginLeft: "auto",
            background: "transparent",
            border: "1px solid var(--border)",
            borderRadius: 6,
            padding: "0.25rem 0.75rem",
            cursor: "pointer",
            fontSize: "0.75rem",
            color: "var(--text-secondary)",
            display: "flex",
            alignItems: "center",
            gap: "0.375rem",
          }}
          title="刷新最新新闻"
        >
          {refreshing ? "刷新中..." : "刷新"}
        </button>
      </div>
      <NewsFilter categories={CATS} active={newsCat} onChange={setNewsCat} />
      <motion.div
        className="news-grid"
        variants={staggerContainer}
        initial="hidden"
        animate="visible"
      >
        {filteredNews.slice(0, newsShow).map((n, i) => (
          <NewsCard key={i} item={n} />
        ))}
      </motion.div>
      {filteredNews.length > newsShow && (
        <button
          onClick={() =>
            setNewsShow((n) => Math.min(n + 10, filteredNews.length))
          }
          style={{
            width: "100%",
            padding: "0.625rem",
            border: "none",
            background: "transparent",
            color: "var(--text-secondary)",
            cursor: "pointer",
            fontSize: "0.8125rem",
            fontWeight: 500,
            borderRadius: 999,
          }}
        >
          查看更多 (剩余{filteredNews.length - newsShow}条)
        </button>
      )}
    </>
  )
}
