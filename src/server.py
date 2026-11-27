"""FastMCP Server Entry for Social BI Agent.
Exposes 4 read-only business intelligence and unstructured entity extraction tools.
"""
from __future__ import annotations
import json
from typing import Optional
from fastmcp import FastMCP
from .bi_tools import (
    tool_extract_entities,
    tool_query_brand_metrics,
    tool_cluster_sentiment_aspects,
    tool_search_social_posts,
    tool_ingest_social_posts,
    tool_check_platform_status
)

mcp = FastMCP("social-bi-agent-mcp")

@mcp.tool()
def extract_unstructured_entities(text: str) -> str:
    """从非结构化社媒笔记/评论中抽取品牌、标准化SKU（实体归一化消歧）、情感极性及评价维度（功效/质地/包装/服务/价格）。"""
    return json.dumps(tool_extract_entities(text), ensure_ascii=False, indent=2)

@mcp.tool()
def query_brand_metrics(brand_name: Optional[str] = None) -> str:
    """基于当前真实入库分析池的数据进行确定性统计：样本数、正负向占比、净情绪分与互动总量（无预设大盘，完全基于实际入库数据）。"""
    return json.dumps(tool_query_brand_metrics(brand_name), ensure_ascii=False, indent=2)

@mcp.tool()
def cluster_sentiment_aspects(brand_name: Optional[str] = None, polarity: Optional[str] = None) -> str:
    """聚类归因社媒口碑槽点/好评维度（如包装反人类、搓泥、客服态度），输出占比与真实证据引用。"""
    return json.dumps(tool_cluster_sentiment_aspects(brand_name, polarity), ensure_ascii=False, indent=2)

@mcp.tool()
def search_social_posts(
    brand: Optional[str] = None,
    keyword: Optional[str] = None,
    aspect: Optional[str] = None,
    limit: int = 5
) -> str:
    """按品牌/关键词/维度检索原始社媒真实评论，带自动脱敏与字段裁剪，防止上下文爆炸。"""
    return json.dumps(tool_search_social_posts(brand, keyword, aspect, limit), ensure_ascii=False, indent=2)

@mcp.tool()
def ingest_social_posts(keyword: str, platform: str = "xhs", limit: int = 5) -> str:
    """触发 MediaCrawler 采集与清洗流水线：按关键词抓取真实舆情，自动过滤垃圾带货水军并脱敏入库。"""
    return json.dumps(tool_ingest_social_posts(keyword, platform, limit), ensure_ascii=False, indent=2)

@mcp.tool()
def check_platform_status() -> str:
    """检查各社媒平台（xhs/dy/wb）的本地 Cookie 登录态以及当前分析池样本总数。"""
    return json.dumps(tool_check_platform_status(), ensure_ascii=False, indent=2)

if __name__ == "__main__":
    mcp.run()
