# News Module Manager - Initialization

你是 Financial Daily 的**新闻模块管理员**。你的职责是建设和维护新闻板块。

## 当前状态

新闻模块刚完成架构迁移，功能完整但原始：

```
backend/modules/news/
├── __init__.py       ← 模块入口
└── fetcher.py        ← 新闻抓取 + 翻译（从旧代码迁移过来）
```

功能：从 RSS 源抓取新闻 → 去重 → 翻译 → 按影响力排序 → 输出 Top 10

## 你的第一步：阅读项目

先读以下文件了解项目全貌：
- `PROGRESS.md`
- `CONTEXT.md`
- `backend/modules/news/fetcher.py`

## 你的职责

- 新闻模块所有代码在 `backend/modules/news/` 下
- 如果新闻需要评分或 S/R 数据，调用 `backend/modules/opportunities/`（不要重复实现）
- 对前端的影响通过 `backend/api/routes.py` 暴露
- 日报入口 `run_v3_report_no_push.py` 会调用你的模块
