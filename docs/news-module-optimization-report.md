# News Module Optimization Report

> 2026-07-28 | Codex Session Summary

---

## 问题诊断

新闻模块管理对话中出现的 "Error submitting message" 经排查，确认**不是应用代码错误**，而是 Codex 平台在 Agent 提交超大消息（35 KB 实现计划文档）时触发的大小限制。应用代码本身没有该字符串。

---

## 发现的真实问题

| 问题 | 原因 | 影响 |
|---|---|---|
| 管线超时（82s） | 先翻译 70 条再排序取 top N | `/api/news/live` 必然超时 |
| 双重翻译 | `run_v3_report_no_push.py` 调用 `translate_news(fetch_all_news(10))`，fetch 已翻译 | 浪费一倍时间 |
| 调度器导入失效 | `scheduler.py` 引用已不存在的 `backend.fetcher.news` | 调度器无法启动 |
| 后端未运行 | 8765 端口无进程 | 前端无法访问 |

---

## 完成的修复

### 1. 管线拆分与重排序

**文件**: `backend/modules/news/ai_pipeline.py`

将原来的 `classify_and_translate` 单体函数拆分为三个独立函数：

| 函数 | 功能 | 网络调用 | 耗时 |
|---|---|---|---|
| `classify_items()` | 关键词分类 + 情绪判定 | 无 | < 0.1s |
| `translate_items()` | AI 或 Google 翻译 | 有 | ~2-30s |
| `classify_and_translate()` | 保持向后兼容 | 有 | 原有速度 |

**文件**: `backend/modules/news/__init__.py`

新管线流程：
```
抓取 RSS (10源, ~9s) → 关键词分类 (<0.1s) → 排序取 Top N (<0.1s) → 仅翻译 Top N
```

### 2. 智谱 GLM-4-Flash AI 集成

- 设置环境变量 `ZHIPU_API_KEY` 即可启用 AI 批量翻译
- 无 key 时自动降级为 Google Translate
- API Key: 已配置（智谱免费 tier，每天数百次调用）
- 模型: `glm-4-flash`（免费）

### 3. API 缓存层

**新文件**: `backend/modules/news/cache.py`

- 基于 TTL 的内存缓存（默认 5 分钟）
- 缓存 key 按 `(top_n, category)` 隔离
- 最大 20 条缓存条目，超出自动淘汰最旧项

**文件**: `backend/api/routes.py`

`/api/news/live` 端点新增：
- 自动缓存：命中缓存时响应体含 `"cached": true`
- `?force=true` 参数强制跳过缓存

### 4. Bug 修复

| 文件 | 修改 |
|---|---|
| `run_v3_report_no_push.py` | `translate_news(fetch_all_news(10))` → `fetch_all_news(10)` |
| `backend/scheduler.py` | `from .fetcher.news import` → `from .modules.news import` |

### 5. 前端重新构建

- 清空 `frontend/dist/` 后重新 `vite build`
- 确认构建产物包含所有 UI 组件（刷新按钮、分类标签、情绪色条）

---

## 性能对比

| 场景 | 优化前 | 优化后 | 提升 |
|---|---|---|---|
| 关键词模式（无 AI key） | 82s | 18s | **4.5x** |
| AI 模式（Zhipu GLM） | N/A | 43s（首次）/ 2s（缓存） | -- |
| 缓存命中 | N/A | ~2s | 即时 |

---

## 验证结果

- `pytest tests/test_news_module.py` — **7/7 通过**
- `GET /api/news/live?top_n=5` — 冷启动 42.2s / 缓存命中 2.0s / force=true 42.5s
- 后端运行在 `http://localhost:8765`

---

## 相关文件

```
backend/modules/news/
  ai_pipeline.py    ← 拆分 classify + translate
  __init__.py       ← 新管线顺序
  cache.py          ← 新增 TTL 缓存

backend/api/routes.py        ← 缓存集成 + force 参数
run_v3_report_no_push.py    ← 修复双重翻译
backend/scheduler.py         ← 修复导入路径
frontend/dist/               ← 重新构建
```
