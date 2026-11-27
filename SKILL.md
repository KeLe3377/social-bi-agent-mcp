---
name: social-bi-agent-mcp
description: 企业经营管理与社媒商业洞察 MCP 技能。支持多平台（小红书/抖音/微博）MediaCrawler 真实采集、垃圾广告过滤、实体消歧、无预设大盘的确定性池内统计与口碑槽点归因。
---

# Social BI Agent Skill（社媒商业洞察规范）

## 核心工作流与工程红线
1. **先察觉认证状态再采集**：在执行采集任务或被问及数据源状态时，优先调用 `check_platform_status()` 检查 `xhs / dy / wb` 的真实登录态 Cookie 与当前分析池样本数，优先挑选已登录平台执行采集。
2. **禁止编造与虚假兜底**：如果 `ingest_social_posts` 返回 0 条或失败（`scrape_mode` 为 `empty` / `error`），必须如实向用户汇报返回的错误日志，严禁模型自行编造评论或数据。
3. **确定性算子下沉（杜绝口算幻觉）**：样本量、平台分布、正负向比例、净情绪分与互动总量一律通过 `query_brand_metrics` 获取，禁止模型直接心算百分比。
4. **可追溯商业诊断**：使用 `cluster_sentiment_aspects` 和 `search_social_posts` 提取真实评论原文作为证据引用，输出有据可查的经营建议。
