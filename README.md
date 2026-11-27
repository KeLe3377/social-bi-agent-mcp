# Social BI Agent MCP (企业经营管理与社媒商业洞察智能体)

[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://www.python.org/)
[![FastMCP](https://img.shields.io/badge/MCP-FastMCP-green.svg)](https://github.com/jlowin/fastmcp)
[![Tests](https://img.shields.io/badge/Tests-9%20Passed-brightgreen.svg)](tests/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Live Demo](https://img.shields.io/badge/Live%20Demo-GitHub%20Pages-success.svg)](https://kele3377.github.io/social-bi-agent-mcp/)

> 🚀 **在线交互体验站**：[https://kele3377.github.io/social-bi-agent-mcp/](https://kele3377.github.io/social-bi-agent-mcp/)  
> （支持免 Key 模式一键演示、实时端到端数据采集清洗流水线，以及输入个人 Key 体验真实 ReAct 多步推理与工具调用）

---

## 📖 项目定位与痛点背景

在消费品与电商企业经营决策中，利用大语言模型（LLM）分析海量非结构化社媒评论（小红书、抖音、微博）和经营财务报表时，面临四大行业通病：
1. **上游脏数据与黑产水军泛滥**：原始社媒数据充斥着带货链接、兼职刷单与 HTML 噪声，直接灌入 Agent 极易导致意图走偏。
2. **大模型数学口算严重幻觉**：直接让大模型计算声量份额（SOV%）、环比增长率（MoM%）或好感度比例时，极易编造虚假数字，严重误导高管决策。
3. **社媒实体歧义与长尾漂移**：社媒口语化叫法繁多（如“小绿瓶”、“绿宝瓶平替”指代同一标准 SKU），传统分词极易漏判或错配。
4. **海量长文本导致的上下文爆炸**：直接将上万条原始评论无序灌入 Prompt，导致 Context 溢出与注意力崩溃。

**`social-bi-agent-mcp`** 是一个专为企业经营管理与社媒商业智能设计的全链路 Agent 系统：
- **端到端采集与 ETL 流水线 (`src/ingestion`)**：借鉴 `MediaCrawler` 架构，采用 **Playwright 无头浏览器（反检测 + 网络响应拦截 + Cookie 持久化）**支持 **小红书 / 抖音 / 微博** 多平台数据摄入，自动剥离 HTML、过滤黑产水军广告，并执行手机号/私信 PII 脱敏。
- **确定性算子下沉（Computation Pushdown）**：所有指标（SOV、MoM、净情绪分）由底层 Python 算子精准计算，彻底绝杜绝模型数值幻觉。
- **实体抽取与别名消歧（Entity Disambiguation）**：建立标准品类目录与同义词库，自动将“小绿瓶”归一化为“珀澜清爽修护精华液”。
- **细粒度槽点归因与证据链可追溯**：按“功效/质地/包装/服务/价格”多维聚类，输出量化占比并附带真实评论证据。

---

## 🛠️ MCP 核心工具链

| 工具名称 | 输入参数 | 核心职责与防幻觉机制 |
| :--- | :--- | :--- |
| `check_platform_status` | 无 | **登录态感知**：实时检查小红书(`xhs`)/抖音(`dy`)/微博(`wb`)的 Cookie 登录态及分析池样本数 |
| `ingest_social_posts` | `keyword, platform, limit` | **MediaCrawler 采集流水线**：抓取真实舆情，自动过滤垃圾带货水军并脱敏入库（绝不注入假数据） |
| `query_brand_metrics` | `brand_name: Optional[str]` | **确定性池内统计**：基于真实入库样本计算平台分布、正负向占比与净情绪分，杜绝模型心算 |
| `extract_unstructured_entities` | `text: str` | **非结构化抽取**：识别品牌、标准化 SKU（别名消歧）与评价维度（功效/质地/包装等） |
| `cluster_sentiment_aspects` | `brand_name, polarity` | **口碑槽点归因**：聚类负向差评与正向好评维度，输出真实评论证据片段 |
| `search_social_posts` | `brand, keyword, aspect, limit` | **证据链检索**：支持按维度过滤原始贴文，严格字段投影防止上下文爆炸 |

---

## 📡 命令行采集与扫码登录 (CLI Ingestion)

```bash
# 1. 首次使用可启动有头浏览器扫码保存平台登录态 Cookie（支持 xhs / douyin / weibo）
python -m src.ingestion.collector --login xhs

# 2. 使用 Playwright 无头浏览器抓取指定平台讨论，自动去噪、过滤水军、脱敏并入库
python -m src.ingestion.collector --keyword "珀澜" --platform xhs --limit 10
```

---

## 🧪 自动化测试验证 (Pytest)

```bash
$ env:PYTHONPATH="." python -m pytest tests/ -v
============================= test session starts =============================
tests/test_ingestion.py::test_cleaner_html_and_spam_detection PASSED     [ 12%]
tests/test_ingestion.py::test_transform_raw_to_cleaned PASSED            [ 25%]
tests/test_ingestion.py::test_collector_pipeline_and_mcp_tool PASSED     [ 37%]
tests/test_social_bi.py::test_sanitizer_pii_and_injection PASSED         [ 50%]
tests/test_social_bi.py::test_alias_normalization_and_aspect_extraction PASSED [ 62%]
tests/test_social_bi.py::test_computation_pushdown_metrics PASSED        [ 75%]
tests/test_social_bi.py::test_sentiment_aspect_clustering PASSED         [ 87%]
tests/test_social_bi.py::test_fastmcp_server_tools_return_valid_json PASSED [100%]
============================== 8 passed in 10.41s =============================
```
```

---

## 🚀 极速启动与 Agent MCP 接入

### 1. 本地真机 Web 交互台（含扫码登录与 MediaCrawler 真实抓取）
```bash
# 安装依赖（推荐使用 uv 极速安装）
uv pip install -r requirements.txt

# 启动本地黑白层级 Agent 交互台（http://127.0.0.1:8765）
python -m src.local_web
```

### 2. 30 秒接入你的 Agent（Cursor / Claude Desktop / Windsurf / Antigravity）
仓库根目录已内置标准 `.mcp.json` 与 `SKILL.md`。在任意支持 MCP 的客户端配置中加入以下片段即可直接调度 6 大工具：
```json
{
  "mcpServers": {
    "social-bi-agent-mcp": {
      "command": "python",
      "args": ["-m", "src.server"],
      "cwd": "E:/project/JDresume/social-bi-agent-mcp",
      "env": {
        "PYTHONPATH": "E:/project/JDresume/social-bi-agent-mcp"
      }
    }
  }
}
```
*(若使用独立 Conda 环境，将 `command` 替换为你的解释器路径，如 `D:/conda_envs/Agent/python.exe` 即可。)*
