"""News data model."""
from dataclasses import dataclass, field


@dataclass
class NewsItem:
    title: str
    source: str
    url: str = ""
    published: str = ""
    summary: str = ""
    category: str = "general"
    sentiment: str = "neutral"
    credibility: int = 2
    impact_score: float = 0
    title_cn: str = ""
    summary_cn: str = ""

    def to_dict(self) -> dict:
        """Convert to frontend-compatible dict (matches shared/types.ts NewsItem)."""
        return {
            "title": self.title_cn or self.title,
            "source": self.source,
            "url": self.url,
            "published": self.published,
            "summary": self.summary_cn or self.summary[:100],
            "category": self.category,
            "sentiment": self.sentiment,
            "credibility": self.credibility,
        }
