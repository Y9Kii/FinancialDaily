"""News sources and keyword dictionaries."""

# RSS sources: (name, url, category, credibility)
RSS_SOURCES = [
    # --- Retained ---
    ("CoinDesk", "https://feeds.feedburner.com/coindesk", "crypto", 3),
    ("CoinTelegraph", "https://cointelegraph.com/rss", "crypto", 3),
    ("Bloomberg", "https://feeds.bloomberg.com/markets/news.rss", "macro", 3),
    ("CNBC", "https://search.cnbc.com/rs/search/combinedcms/view.xml?partnerId=wrss01&id=100003114", "macro", 3),
    ("Yahoo Finance", "https://feeds.finance.yahoo.com/rss/2.0/headline?s=^GSPC&region=US&lang=en-US", "macro", 2),
    # --- New RSS ---
    ("WSJ Markets", "https://feeds.a.dj.com/rss/RSSMarketsMain.xml", "macro", 3),
    ("Reuters Business", "https://www.reutersagency.com/feed/?taxonomy=best-sectors&post_type=best&best-sectors=business-finance", "macro", 3),
    # Jin10 flash news (may be blocked in mainland China; fails silently if unreachable)
    ("Jin10", "https://www.jin10.com/rss", "macro", 2),
    ("Decrypt", "https://decrypt.co/feed", "crypto", 3),
    ("The Block", "https://www.theblock.co/rss/feed.xml", "crypto", 3),
]

# Real-time API sources (non-RSS)
# CryptoPanic free tier: no API key needed for public posts endpoint
CRYPTOPANIC_API = "https://cryptopanic.com/api/v1/posts/?auth_token={token}&public=true&kind=news"

# Keyword dictionaries for fallback classification
POS_WORDS = ["surge", "rally", "jump", "soar", "rise", "gain", "record", "break", "bull", "boost", "beat", "high", "green"]
NEG_WORDS = ["crash", "plunge", "drop", "fall", "sink", "fear", "bear", "loss", "layoff", "ban", "probe", "investigation", "warn", "risk"]
CRYPTO_KW = ["bitcoin", "btc", "ethereum", "eth", "crypto", "blockchain", "defi", "nft", "token", "coin", "binance", "solana", "xrp"]
MACRO_KW = ["fed", "gdp", "inflation", "rate", "job", "employment", "cpi", "ppi", "treasury", "yield", "recession", "central bank", "interest rate"]
EARNINGS_KW = ["earnings", "revenue", "profit", "quarter", "q1", "q2", "q3", "q4", "fiscal", "report", "guidance"]
REG_KW = ["sec", "cfc", "regulation", "ban", "lawsuit", "court", "legal", "regulator", "compliance", "enforcement"]
