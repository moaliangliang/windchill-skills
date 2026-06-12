"""
server.py — Windchill MCP Knowledge Server.

Provides MCP tools for Windchill API lookup:
  - lookup_class: 查询类的完整信息
  - search_api: 全文搜索 API
  - lookup_method: 查询方法签名
  - lookup_table: 查询数据库表结构（列名、类型）
  - search_schema: 搜索数据库表结构（表名/列名关键词）
  - search_codebase: 搜索公司代码库
  - search_implementation: 搜索方法实现体
  - explain_method: 查看方法实现体
  - validate_api_usage: 验证 API 存在性

Run: python server.py
"""

import os
import sys
import json

from mcp.server.fastmcp import FastMCP

from .knowledge_base import KnowledgeBase, SchemaKnowledgeBase
from .codebase_index import search_codebase as cb_search
from .code_validator import (
    validate_java_code,
    validate_java_code_with_annotations,
)

# Data dir: <package>/../data/ (works both in dev and pip install)
PACKAGE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(os.path.dirname(PACKAGE_DIR), "data")
DB_PATH = os.environ.get(
    "WINDCHILL_API_DB",
    os.path.join(DATA_DIR, "windchill_api.db")
)
CODEBASE_DB_PATH = os.environ.get(
    "WINDCHILL_CODEBASE_DB",
    os.path.join(DATA_DIR, "codebase_index.db")
)

kb = KnowledgeBase(DB_PATH)
SCHEMA_DB_PATH = os.environ.get(
    "WINDCHILL_SCHEMA_DB",
    os.path.join(DATA_DIR, "windchill_schema.db")
)
skb = SchemaKnowledgeBase(SCHEMA_DB_PATH)
mcp = FastMCP("windchill-knowledge")


@mcp.tool()
def lookup_class(class_name: str) -> str:
    """查询 Windchill 类的完整信息（继承层次、方法列表、字段列表）

    Args:
        class_name: 类的完整或部分名称，如 "wt.part.WTPart" 或 "WTPart"
    """
    try:
        return kb.lookup_class(class_name)
    except Exception as e:
        return json.dumps({"error": str(e)}, ensure_ascii=False)


@mcp.tool()
def search_api(query: str) -> str:
    """全文搜索 Windchill API（类名、方法、参数）

    Args:
        query: 搜索关键词，如 "QueryResult WTPart child"
    """
    try:
        return kb.search_api(query)
    except Exception as e:
        return json.dumps({"error": str(e)}, ensure_ascii=False)


@mcp.tool()
def lookup_method(class_name: str, method_name: str) -> str:
    """查询指定类中特定方法的完整签名（含参数类型、异常、重载信息）

    Args:
        class_name: 类名，如 "wt.part.WTPart"
        method_name: 方法名，如 "setName"
    """
    try:
        return kb.lookup_method(class_name, method_name)
    except Exception as e:
        return json.dumps({"error": str(e)}, ensure_ascii=False)


@mcp.tool()
def search_codebase(query: str, file_type: str = "", project: str = "") -> str:
    """搜索公司 Windchill 定制代码库，查找已有实现案例供参考复用

    Args:
        query: 搜索关键词，如 "WTPart"、"ActionDelegate"、"CustomEventListener"
        file_type: 文件类型过滤（可选），如 "java"、"xml"、"jsp"
        project: 项目名过滤（可选），如 "export_cad"
    """
    try:
        return cb_search(CODEBASE_DB_PATH, query, file_type, project)
    except Exception as e:
        return json.dumps({"error": str(e)}, ensure_ascii=False)


@mcp.tool()
def search_implementation(query: str, top_k: int = 10) -> str:
    """搜索方法实现体（需知识库包含 CFR 反编译数据）

    在带方法体的知识库中搜索实现模式、API 调用方式等。

    Args:
        query: 搜索关键词，如 "QuerySpec"、"navigate"、"BOM"
        top_k: 返回结果数上限（默认 10）
    """
    try:
        return kb.search_implementation(query, top_k)
    except Exception as e:
        return json.dumps({"error": str(e)}, ensure_ascii=False)


@mcp.tool()
def explain_method(class_name: str, method_name: str,
                   param_types: str = "") -> str:
    """查看方法的完整实现体（需知识库包含 CFR 反编译数据）

    当需要理解 API 的内部实现逻辑时使用。

    Args:
        class_name: 类名，如 "wt.bom.BOMServiceHelper"
        method_name: 方法名，如 "navigate"
        param_types: 参数类型（可选），如 "BomWalkCriteria"，用于区分重载
    """
    try:
        return kb.explain_method(class_name, method_name, param_types)
    except Exception as e:
        return json.dumps({"error": str(e)}, ensure_ascii=False)


@mcp.tool()
def validate_api_usage(class_name: str, method_name: str = "",
                       param_count: int = -1) -> str:
    """验证 Windchill API 调用是否存在，用于检测幻觉

    Args:
        class_name: 类名，如 "wt.part.WTPart"
        method_name: 方法名（可选），如 "setName"
        param_count: 参数个数（可选），用于区分重载
    """
    try:
        return kb.validate_api_usage(class_name, method_name, param_count)
    except Exception as e:
        return json.dumps({"error": str(e)}, ensure_ascii=False)


@mcp.tool()
def lookup_table(table_name: str) -> str:
    """查询 Windchill 数据库表的完整结构（列名、类型、可空性、主键）

    Args:
        table_name: 表名，如 "WTPART"、"WTPARTMASTER"、"VERSIONINFO"
    """
    try:
        return kb.lookup_table(table_name)
    except Exception as e:
        return json.dumps({"error": str(e)}, ensure_ascii=False)


@mcp.tool()
def search_schema(query: str) -> str:
    """搜索 Windchill 数据库表结构（按表名、列名、业务描述、Java 类搜索）

    增强版搜索，支持中文关键词（如"物料"、"文档"、"生命周期"）。
    当需要查找某个字段属于哪个表，或查找相关的表时使用。

    Args:
        query: 搜索关键词，如 "WTPART"、"物料"、"文档"、"生命周期"
    """
    try:
        return skb.search_schema(query)
    except FileNotFoundError:
        try:
            return kb.search_schema(query)
        except Exception as e2:
            return json.dumps({"error": str(e2)}, ensure_ascii=False)
    except Exception as e:
        return json.dumps({"error": str(e)}, ensure_ascii=False)


@mcp.tool()
def validate_java(source_code: str) -> str:
    """验证 Java 代码中的 Windchill API 引用是否存在（检测幻觉）

    验证 import、extends/implements、方法调用等所有 Windchill API 引用。
    区分"知识缺口"（包未索引 → 警告）和"幻觉"（包已索引但类不存在 → 错误）。

    Args:
        source_code: Java 源代码文本
    """
    try:
        return validate_java_code(source_code, kb)
    except Exception as e:
        return json.dumps({"error": str(e)}, ensure_ascii=False)


@mcp.tool()
def validate_java_with_annotations(source_code: str) -> str:
    """验证 Java 代码并返回带注释标记的源码（推荐使用）

    与 validate_java 功能相同，但额外返回：
      1. annotated_source: 在问题行后插入 // GWC-REVIEW 注释的源码
      2. summary: 简洁的通过/警告/错误计数
      3. report: 完整的逐项验证报告

    生成代码后，优先使用此工具替代 validate_java。

    Args:
        source_code: Java 源代码文本
    """
    try:
        return validate_java_code_with_annotations(source_code, kb)
    except Exception as e:
        return json.dumps({"error": str(e)}, ensure_ascii=False)


@mcp.tool()
def explain_table(table_name: str) -> str:
    """查询 Windchill 数据库表的完整业务信息（含所属模块、字段含义、关键业务说明）

    与 lookup_table 不同，此工具返回的业务描述来自 PDMLink 表结构说明文档，
    包含字段的中文业务含义、关键业务字段说明、所属模块等语义信息。

    Args:
        table_name: 表名，如 "WTPART"、"WTPARTMASTER"、"APPLICATIONDATA"
    """
    try:
        return skb.explain_table(table_name)
    except Exception as e:
        return json.dumps({"error": str(e)}, ensure_ascii=False)


@mcp.tool()
def search_queries(keyword: str = "") -> str:
    """搜索常用 SQL 查询模式（如 BOM 查询、Part 关联文档、EPM 结构）

    不传 keyword 返回所有查询模式列表。

    Args:
        keyword: 搜索关键词（可选），如 "BOM"、"Part"、"文档"、"EPM"
    """
    try:
        return skb.search_queries(keyword)
    except Exception as e:
        return json.dumps({"error": str(e)}, ensure_ascii=False)


@mcp.tool()
def list_modules() -> str:
    """列出 PDMLink 表结构文档中的所有模块及其包含的表

    如"Part 管理"、"BOM 结构"、"Document 管理"、"EPM/CAD 文档管理"等。
    """
    try:
        return skb.list_modules()
    except Exception as e:
        return json.dumps({"error": str(e)}, ensure_ascii=False)


def main():
    mcp.run()


if __name__ == "__main__":
    main()
