# Social BI Agent MCP (企业经营管理与社媒商业洞察智能体)

[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://www.python.org/)
[![FastMCP](https://img.shields.io/badge/MCP-FastMCP-green.svg)](https://github.com/jlowin/fastmcp)
[![Tests](https://img.shields.io/badge/Tests-5%20Passed-brightgreen.svg)](tests/test_social_bi.py)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Live Demo](https://img.shields.io/badge/Live%20Demo-GitHub%20Pages-success.svg)](https://kele3377.github.io/social-bi-agent-mcp/)

> 🚀 **在线交互体验站**：[https://kele3377.github.io/social-bi-agent-mcp/](https://kele3377.github.io/social-bi-agent-mcp/)  
> （支持免 Key 模式一键演示，以及输入个人 Key 体验真实 ReAct 多步推理与工具调用）

---

## 📖 项目定位与痛点背景

在消费品与电商企业经营决策中，利用大语言模型（LLM）分析海量非结构化社媒评论（小红书、抖音、微博）和经营财务报表时，面临三大行业通病：
1. **大模型数学口算严重幻觉**：直接让大模型计算声量份额（SOV%）、环比增长率（MoM%）或好感度比例时，极易编造虚假数字，严重误导高管决策。
2. **社媒实体歧义与长尾漂移**：社媒口语化叫法繁多（如“小绿瓶”、“绿宝瓶平替”指代同一标准 SKU），传统分词极易漏判或错配。
3. **海量长文本导致的上下文爆炸**：直接将上万条原始评论无序灌入 Prompt，导致 Context 溢出与注意力崩溃。

**`social-bi-agent-mcp`** 是一个专为企业经营管理与社媒商业智能设计的只读 MCP Agent 服务：
- **确定性算子下沉（Computation Pushdown）**：所有指标（SOV、MoM、净情绪分）由底层 Python 算子精准计算，彻底绝杜绝模型数值幻觉。
- **实体抽取与别名消歧（Entity Disambiguation）**：建立标准品类目录与同义词库，自动将“小绿瓶”归一化为“珀澜清爽修护精华液”。
- **细粒度槽点归因与证据链可追溯**：按“功效/质地/包装/服务/价格”多维聚类，输出量化占比并附带真实评论证据。
- **隐私脱敏与 Prompt 注入拦截**：日志进入模型前自动脱敏手机号、订单号并过滤攻击注入字符。

---

## 🛠️ MCP 核心工具链

| 工具名称 | 输入参数 | 核心职责与防幻觉机制 |
| :--- | :--- | :--- |
| `query_brand_metrics` | `brand_name: Optional[str]` | **确定性统计**：计算大盘声量份额(SOV%)、环比(MoM%)、GMV 与净好感度(NPS)，杜绝模型心算 |
| `extract_unstructured_entities` | `text: str` | **非结构化抽取**：识别品牌、标准化 SKU（别名消歧）与评价维度（功效/质地/包装等） |
| `cluster_sentiment_aspects` | `brand_name, polarity` | **口碑槽点归因**：聚类负向差评与正向好评维度，输出真实评论证据片段 |
| `search_social_posts` | `brand, keyword, aspect, limit` | **证据链检索**：支持按维度过滤原始贴文，严格字段投影防止上下文爆炸 |

---

## 🧪 自动化测试验证 (Pytest)

```bash
$ env:PYTHONPATH="." python -m pytest tests/test_social_bi.py -v
============================= test session starts =============================
tests/test_social_bi.py::test_sanitizer_pii_and_injection PASSED         [ 20%]
tests/test_social_bi.py::test_alias_normalization_and_aspect_extraction PASSED [ 40%]
tests/test_social_bi.py::test_computation_pushdown_metrics PASSED        [ 60%]
tests/test_social_bi.py::test_sentiment_aspect_clustering PASSED         [ 80%]
tests/test_social_bi.py::test_fastmcp_server_tools_return_valid_json PASSED [100%]
============================== 5 passed in 1.62s ==============================
```

---

## 🚀 极速启动

```bash
# 安装依赖
pip install -r requirements.txt

# 启动 FastMCP 服务
python -m src.server
```

在 Claude Desktop / Cursor / Windsurf 的 `.mcp.json` 中配置：
```json
{
  "mcpServers": {
    "social-bi-agent-mcp": {
      "command": "python",
      "args": ["-m", "src.server"],
      "cwd": "/path/to/social-bi-agent-mcp"
    }
  }
}
```
