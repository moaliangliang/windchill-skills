# Layer 1: Windchill MCP Knowledge Server 设计

## 技术选型
- **语言：** Python 3（团队易上手，MCP SDK 成熟）
- **框架：** `mcp` (Model Context Protocol Python SDK)
- **搜索引擎：** SQLite FTS5 (全文搜索) + ripgrep (代码库搜索)
- **部署方式：** 本地命令行启动，由 opencode 自动连接

## 整体架构

```
┌─────────────────────────────────────────────────────────┐
│  opencode 会话                                           │
│  ┌─────────────────────────────────────────────────┐   │
│  │  LLM 通过 tool call 调用 MCP 工具                 │   │
│  └──────────────┬──────────────────────────────────┘   │
└─────────────────┼───────────────────────────────────────┘
                  │ MCP 协议 (stdio)
┌─────────────────▼───────────────────────────────────────┐
│  mcp-windchill-server (Python)                          │
│                                                         │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  │
│  │ API 知识引擎  │  │ 代码库搜索引擎│  │ 模式库引擎    │  │
│  │              │  │              │  │              │  │
│  │ SQLite FTS5  │  │ ripgrep +    │  │ Markdown     │  │
│  │ 索引了API包   │  │ 文件系统扫描  │  │ 模式模板     │  │
│  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘  │
│         │                 │                 │           │
│  ┌──────▼─────────────────▼─────────────────▼───────┐  │
│  │  数据源：API包txt / Javadoc / 代码库 / 指南PDF    │  │
│  └──────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────┘
```

## MCP 工具清单

### 工具 1: `lookup_class`
查询 Windchill 类的完整信息（继承、构造方法、字段、方法）

```
参数: class_name (str) - 完整类名，如 "wt.part.WTPart"
返回: 
  - 继承层次 (extends/implements)
  - 构造方法列表
  - 字段列表（含类型）
  - 方法列表（含签名和异常）
  - 所在包
```

### 工具 2: `search_api`
自由搜索 Windchill API

```
参数: query (str) - 搜索关键词，如 "QueryResult WTPart child"
返回: 匹配的类/方法列表 + 摘要
```

### 工具 3: `lookup_method`
查询特定方法的完整签名

```
参数: class_name (str), method_name (str)
返回: 完整签名、参数说明、异常、所在类
```

### 工具 4: `search_codebase`
在公司的定制代码库中搜索实现案例

```
参数: query (str) - 搜索关键词
      file_pattern (str, 可选) - 文件过滤，如 "*.java"
返回: 匹配的文件列表 + 代码片段 + 文件路径
```

### 工具 5: `get_pattern`
获取 Windchill 开发模式模板

```
参数: pattern_name (str) - 模式名称
      如 "action-delegate", "query-builder", "lifecycle"
返回: 模式描述、关键步骤、代码骨架
```

### 工具 6: `validate_api_usage`
验证 API 调用是否正确

```
参数: class_name, method_name, param_types
返回: 该类和该签名是否存在、正确的参数类型
```

## 数据构建流程

### 第一步：构建 API 知识库
```
1. 解析 windchill_api_packages/*.txt → SQLite FTS5 全文索引
   - 每行：class_name | package | methods | fields | extends | implements
   - 建立 FTS 虚拟表支持模糊搜索

2. 补充 Javadoc HTML 解析（可选增强）
   - 从 HTML 提取详细文档说明
   - 关联到对应的类/方法
```

### 第二步：索引代码库
```
1. 扫描 customization/ 目录下所有 *.java
2. 用 ripgrep 预建立文件名索引
3. 按功能标签分类（action, processor, utility等）
```

### 第三步（可选）：索引 PDF 指南
```
使用 PDF 解析提取章节内容，按主题索引
```

## 启动配置

在 opencode 的 MCP 配置中添加：

```json
{
  "mcpServers": {
    "windchill-knowledge": {
      "command": "python3",
      "args": ["/path/to/mcp-windchill-server/server.py"],
      "env": {
        "WINDCHILL_API_DB": "/path/to/windchill_api.db",
        "WINDCHILL_CODEBASE": "/path/to/customization",
        "WINDCHILL_JAVADOC": "/path/to/Javadoc"
      }
    }
  }
}
```

## 项目文件结构

```
mcp-windchill-server/
├── server.py              # MCP 服务入口，注册所有工具
├── requirements.txt       # mcp, aiosqlite 等依赖
├── knowledge_base.py      # API 知识库引擎（SQLite FTS5）
├── codebase_search.py     # 代码库搜索引擎（ripgrep）
├── pattern_library.py     # 模式库引擎
├── build_index.py         # 构建索引脚本（一次性）
└── data/
    └── windchill_api.db   # 生成的 SQLite 索引文件
```
