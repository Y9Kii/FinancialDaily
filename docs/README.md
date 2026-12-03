# 文档索引

> 规则：**现行文档**放在 `docs/` 根；**按领域**进子目录；**历史版本**统一进 `history/`，只读不改。

## 一、现行文档

| 文档 | 用途 | 维护 |
|---|---|---|
| [`../README.md`](../README.md) | 项目定位、快速开始 | ✅ |
| [`../AGENTS.md`](../AGENTS.md) | 协作与开发约定（改代码前必读） | ✅ |
| [`ARCHITECTURE.md`](ARCHITECTURE.md) | 分层、数据流、评分与交易计划、API | ✅ |
| [`DOMAIN.md`](DOMAIN.md) | 领域术语表 | ✅ |
| [`PROGRESS.md`](PROGRESS.md) | 版本演进与待办（过程记录） | ⚠️ 追加 |
| [`../CHANGELOG.md`](../CHANGELOG.md) | 精简版本历史 | ✅ |
| [`adr/`](adr/) | 12 篇架构决策记录（ADR-0001~0012） | 🔒 |

## 二、按领域归档

| 目录 | 内容 | 数量 |
|---|---|---|
| [`backend/`](backend/) | 评分机制说明、评分机制详解、新闻模块分工 | 3 |
| [`frontend/`](frontend/) | 评分机制前端对接、评分前端 API、前端分工、前端更新 | 4 |
| [`history/`](history/) | v10.0–v10.3 各层级优化报告、交接文档、旧版进度、路径变更 | 13 |
| [`specs/`](specs/) | 设计规格（`specs/`）、实施计划（`plans/`）、任务书（`prompts/`）、验证报告（`reports/`） | 18 |
| [`skills/`](skills/) | 本机技能库使用指南（什么活用什么技能） | 1 |
| [`plans/`](plans/) | 面向未来的行动方案 | 1 |

## 三、命名规则

- 历史文档：`YYYY-MM-DD-主题.md`，例如 `2026-08-04-v10.3完整记录.md`
- 现行文档：大写短名（`README` / `AGENTS` / `ARCHITECTURE` / `DOMAIN` / `PROGRESS`）
- 归档文档内部可能仍引用旧路径（`docs/superpowers/...`），**以本索引为准**，不要照着旧链接找文件
