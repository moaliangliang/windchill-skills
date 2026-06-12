"""
knowledge_base.py — Query engine for Windchill API knowledge base.
Supports both signature-only and full implementation (CFR-decompiled) lookups.
"""

import sqlite3
import json
import os
import re


def sanitize_fts_query(query: str) -> str:
    """Sanitize FTS5 query to avoid syntax errors with special characters."""
    sanitized = re.sub(r'[.()\[\]{}]', ' ', query)
    sanitized = ' '.join(sanitized.split())
    if ' ' in sanitized:
        return f'"{sanitized}"'
    return sanitized


class KnowledgeBase:
    def __init__(self, db_path: str):
        self.db_path = db_path
        self._conn = None

    @property
    def conn(self) -> sqlite3.Connection:
        if self._conn is None:
            if not os.path.exists(self.db_path):
                raise FileNotFoundError(
                    f"Database not found at {self.db_path}. "
                    "Run build_index.py first."
                )
            self._conn = sqlite3.connect(self.db_path)
            self._conn.row_factory = sqlite3.Row
        return self._conn

    def has_bodies(self) -> bool:
        """Check if the database has method bodies (CFR decompiled)."""
        cursor = self.conn.cursor()
        row = cursor.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='method_bodies'"
        ).fetchone()
        return row is not None

    def lookup_class(self, class_name: str) -> str:
        cursor = self.conn.cursor()
        row = cursor.execute(
            "SELECT * FROM classes WHERE full_name = ?", (class_name,)
        ).fetchone()
        if not row:
            row = cursor.execute(
                "SELECT * FROM classes WHERE name = ?", (class_name,)
            ).fetchone()
        if not row:
            rows = cursor.execute(
                "SELECT full_name FROM classes WHERE full_name LIKE ? LIMIT 10",
                (f"%{class_name}%",)
            ).fetchall()
            if rows:
                suggestions = [r['full_name'] for r in rows]
                return json.dumps({
                    "error": f"未找到类 '{class_name}'",
                    "suggestions": suggestions
                }, ensure_ascii=False, indent=2)
            return json.dumps({
                "error": f"未找到类 '{class_name}'"
            }, ensure_ascii=False, indent=2)

        class_id = row['id']
        result = {
            "class": row['full_name'],
            "package": row['package'],
            "kind": row['kind'],
            "is_abstract": bool(row['is_abstract']),
            "is_interface": bool(row['is_interface']),
            "extends": row['extends'],
            "implements": row['implements'],
        }
        methods = cursor.execute(
            "SELECT id, name, return_type, params, exceptions, "
            "is_constructor, is_static, signature "
            "FROM methods WHERE class_id = ? ORDER BY name",
            (class_id,)
        ).fetchall()

        has_body_data = self.has_bodies()
        method_list = []
        for m in methods:
            entry = {
                "name": m['name'],
                "return_type": m['return_type'],
                "params": m['params'],
                "exceptions": m['exceptions'],
                "is_constructor": bool(m['is_constructor']),
                "is_static": bool(m['is_static']),
            }
            if has_body_data:
                body = cursor.execute(
                    "SELECT body_text FROM method_bodies WHERE method_id = ?",
                    (m['id'],)
                ).fetchone()
                if body:
                    entry["has_body"] = True
                    entry["body_preview"] = body['body_text'][:200] + "..." if len(body['body_text']) > 200 else body['body_text']
            method_list.append(entry)

        result["methods"] = method_list
        fields = cursor.execute(
            "SELECT name, type, signature FROM fields WHERE class_id = ? ORDER BY name",
            (class_id,)
        ).fetchall()
        result["fields"] = [
            {"name": f['name'], "type": f['type']}
            for f in fields
        ]
        return json.dumps(result, ensure_ascii=False, indent=2)

    def search_api(self, query: str) -> str:
        cursor = self.conn.cursor()
        safe_query = sanitize_fts_query(query)
        classes = cursor.execute(
            "SELECT cl.full_name, cl.package, cl.name, cl.kind, "
            "cl.is_interface, cl.extends, cl.implements, rank "
            "FROM classes_fts fts "
            "JOIN classes cl ON fts.rowid = cl.id "
            "WHERE classes_fts MATCH ? ORDER BY rank LIMIT 15",
            (safe_query,)
        ).fetchall()
        methods = cursor.execute(
            "SELECT m.id, m.name, m.return_type, m.params, m.signature, "
            "cl.full_name as class_name, rank "
            "FROM methods_fts fts "
            "JOIN methods m ON fts.rowid = m.id "
            "JOIN classes cl ON m.class_id = cl.id "
            "WHERE methods_fts MATCH ? ORDER BY rank LIMIT 15",
            (safe_query,)
        ).fetchall()

        result = {}
        if classes:
            result["classes"] = [
                {
                    "full_name": c['full_name'],
                    "package": c['package'],
                    "name": c['name'],
                    "kind": c['kind'],
                    "is_interface": bool(c['is_interface']),
                    "extends": c['extends'],
                    "implements": c['implements'],
                }
                for c in classes
            ]
        if methods:
            has_body = self.has_bodies()
            method_list = []
            for m in methods:
                entry = {
                    "class": m['class_name'],
                    "name": m['name'],
                    "return_type": m['return_type'],
                    "params": m['params'],
                }
                if has_body:
                    body = cursor.execute(
                        "SELECT body_text FROM method_bodies WHERE method_id = ?",
                        (m['id'],)
                    ).fetchone()
                    if body:
                        entry["has_body"] = True
                method_list.append(entry)
            result["methods"] = method_list

        if not classes and not methods:
            like = cursor.execute(
                "SELECT full_name, package FROM classes "
                "WHERE full_name LIKE ? OR package LIKE ? OR name LIKE ? "
                "LIMIT 10",
                (f'%{query}%', f'%{query}%', f'%{query}%')
            ).fetchall()
            if like:
                return json.dumps({
                    "fallback": f"FTS5 未匹配 '{query}'，以下是模糊匹配结果",
                    "classes": [
                        {"full_name": r['full_name'], "package": r['package']}
                        for r in like
                    ]
                }, ensure_ascii=False, indent=2)
            return json.dumps({
                "error": f"未找到与 '{query}' 相关的结果",
                "suggestion": "尝试更短的搜索词，如 'WTPart'、'QueryResult'"
            }, ensure_ascii=False, indent=2)
        return json.dumps(result, ensure_ascii=False, indent=2)

    def lookup_method(self, class_name: str, method_name: str) -> str:
        cursor = self.conn.cursor()
        cls = cursor.execute(
            "SELECT id, full_name, package FROM classes WHERE full_name = ? OR name = ?",
            (class_name, class_name)
        ).fetchone()
        if not cls:
            return json.dumps({
                "error": f"未找到类 '{class_name}'"
            }, ensure_ascii=False, indent=2)
        methods = cursor.execute(
            "SELECT id, name, return_type, params, exceptions, "
            "is_constructor, is_static "
            "FROM methods WHERE class_id = ? AND name = ?",
            (cls['id'], method_name)
        ).fetchall()
        if not methods:
            return json.dumps({
                "error": f"在 {cls['full_name']} 中未找到方法 '{method_name}'"
            }, ensure_ascii=False, indent=2)

        has_body = self.has_bodies()
        overloads = []
        for m in methods:
            entry = {
                "return_type": m['return_type'],
                "params": m['params'],
                "exceptions": m['exceptions'],
                "is_constructor": bool(m['is_constructor']),
                "is_static": bool(m['is_static']),
            }
            if has_body:
                body = cursor.execute(
                    "SELECT body_text FROM method_bodies WHERE method_id = ?",
                    (m['id'],)
                ).fetchone()
                if body:
                    entry["body"] = body['body_text']
            overloads.append(entry)

        result = {
            "class": cls['full_name'],
            "method": method_name,
            "overloads": overloads,
        }
        return json.dumps(result, ensure_ascii=False, indent=2)

    def search_implementation(self, query: str, top_k: int = 10) -> str:
        """Search method implementations by keyword or pattern in body text.

        Only works when database was built with --with-bodies (CFR decompiled).
        """
        if not self.has_bodies():
            return json.dumps({
                "error": "当前知识库未包含方法体。请先使用 --with-bodies 参数运行 build_index.py",
                "hint": "1) 在公司服务器运行 decompile_packages.py\n"
                        "2) 将反编译结果复制到本机\n"
                        "3) 运行 build_index.py --with-bodies --data-dir <目录>"
            }, ensure_ascii=False, indent=2)

        cursor = self.conn.cursor()
        safe_query = sanitize_fts_query(query)

        # Try FTS5 search on method bodies
        try:
            results = cursor.execute(
                "SELECT mb.id, mb.body_text, m.name as method_name, "
                "m.params, m.return_type, "
                "cl.full_name as class_name, cl.package, "
                "rank "
                "FROM method_bodies_fts fts "
                "JOIN method_bodies mb ON fts.rowid = mb.id "
                "JOIN methods m ON mb.method_id = m.id "
                "JOIN classes cl ON m.class_id = cl.id "
                "WHERE method_bodies_fts MATCH ? "
                "ORDER BY rank LIMIT ?",
                (safe_query, top_k)
            ).fetchall()
        except sqlite3.OperationalError:
            # FTS5 syntax error, fall back to LIKE
            results = cursor.execute(
                "SELECT mb.id, mb.body_text, m.name as method_name, "
                "m.params, m.return_type, "
                "cl.full_name as class_name, cl.package "
                "FROM method_bodies mb "
                "JOIN methods m ON mb.method_id = m.id "
                "JOIN classes cl ON m.class_id = cl.id "
                "WHERE mb.body_text LIKE ? "
                "LIMIT ?",
                (f'%{query}%', top_k)
            ).fetchone()

        if not results:
            # Fallback: LIKE search
            results = cursor.execute(
                "SELECT mb.id, mb.body_text, m.name as method_name, "
                "m.params, m.return_type, "
                "cl.full_name as class_name, cl.package "
                "FROM method_bodies mb "
                "JOIN methods m ON mb.method_id = m.id "
                "JOIN classes cl ON m.class_id = cl.id "
                "WHERE mb.body_text LIKE ? "
                "LIMIT ?",
                (f'%{query}%', top_k)
            ).fetchall()

        if not results:
            return json.dumps({
                "error": f"未找到与 '{query}' 相关的实现",
                "suggestion": "尝试其他关键词，或确认知识库已导入方法体"
            }, ensure_ascii=False, indent=2)

        items = []
        for r in results:
            items.append({
                "class": r['class_name'],
                "package": r['package'],
                "method": r['method_name'],
                "params": r['params'],
                "return_type": r['return_type'],
                "body": r['body_text'],
            })

        return json.dumps({
            "query": query,
            "results_count": len(items),
            "results": items,
        }, ensure_ascii=False, indent=2)

    def explain_method(self, class_name: str, method_name: str,
                       param_types: str = "") -> str:
        """Get the full implementation body of a specific method.

        Args:
            class_name: 类名
            method_name: 方法名
            param_types: 参数类型列表，用于区分重载（可选）
        """
        cursor = self.conn.cursor()
        cls = cursor.execute(
            "SELECT id, full_name FROM classes WHERE full_name = ? OR name = ?",
            (class_name, class_name)
        ).fetchone()
        if not cls:
            return json.dumps({
                "error": f"未找到类 '{class_name}'"
            }, ensure_ascii=False, indent=2)

        # Find matching methods
        if param_types:
            methods = cursor.execute(
                "SELECT id, name, params, return_type "
                "FROM methods WHERE class_id = ? AND name = ? AND params LIKE ?",
                (cls['id'], method_name, f'%{param_types}%')
            ).fetchall()
        else:
            methods = cursor.execute(
                "SELECT id, name, params, return_type "
                "FROM methods WHERE class_id = ? AND name = ?",
                (cls['id'], method_name)
            ).fetchall()

        if not methods:
            return json.dumps({
                "error": f"在 {cls['full_name']} 中未找到方法 '{method_name}'"
            }, ensure_ascii=False, indent=2)

        if not self.has_bodies():
            return json.dumps({
                "error": "当前知识库未包含方法体",
                "hint": "请使用 --with-bodies 参数重建知识库"
            }, ensure_ascii=False, indent=2)

        result = {
            "class": cls['full_name'],
            "method": method_name,
            "overloads": [],
        }
        for m in methods:
            body = cursor.execute(
                "SELECT body_text FROM method_bodies WHERE method_id = ?",
                (m['id'],)
            ).fetchone()
            entry = {
                "params": m['params'],
                "return_type": m['return_type'],
            }
            if body:
                entry["body"] = body['body_text']
            else:
                entry["body"] = "(无实现体 - 抽象/本地方法)"
            result["overloads"].append(entry)

        return json.dumps(result, ensure_ascii=False, indent=2)

    def lookup_table(self, table_name: str) -> str:
        """查询数据库表的完整结构（列名、类型、可空性）

        按表名精确匹配，支持大小写不敏感和模糊匹配。

        Args:
            table_name: 表名，如 "WTPART"、"WTPARTMASTER"
        """
        cursor = self.conn.cursor()
        tables = cursor.execute(
            "SELECT * FROM db_tables WHERE UPPER(table_name) = UPPER(?)",
            (table_name,)
        ).fetchall()

        if not tables:
            # Try LIKE match
            tables = cursor.execute(
                "SELECT * FROM db_tables WHERE UPPER(table_name) LIKE UPPER(?)",
                (f'%{table_name}%',)
            ).fetchall()

        if not tables:
            return json.dumps({
                "error": f"未找到表 '{table_name}'",
                "suggestion": "使用 search_schema 搜索相关表"
            }, ensure_ascii=False, indent=2)

        result_list = []
        for t in tables:
            columns = cursor.execute(
                "SELECT column_name, data_type, data_length, nullable "
                "FROM db_columns WHERE table_name = ? "
                "ORDER BY column_name",
                (t['table_name'],)
            ).fetchall()
            result_list.append({
                "table_name": t['table_name'],
                "column_count": t['column_count'],
                "columns": [
                    {
                        "column_name": c['column_name'],
                        "data_type": c['data_type'],
                        "data_length": c['data_length'],
                        "nullable": c['nullable'] == 'Y',
                    }
                    for c in columns
                ]
            })

        return json.dumps(result_list if len(result_list) > 1 else result_list[0],
                          ensure_ascii=False, indent=2)

    def search_schema(self, query: str) -> str:
        """搜索数据库表结构（表名、列名匹配）

        可按关键词搜索相关的表和字段。

        Args:
            query: 搜索关键词，如 "WTPART"、"NUMBER"、"DESCRIPTION"
        """
        cursor = self.conn.cursor()
        up = query.upper()

        # Search tables
        tables = cursor.execute(
            "SELECT * FROM db_tables WHERE UPPER(table_name) LIKE ? "
            "ORDER BY column_count DESC LIMIT 20",
            (f'%{up}%',)
        ).fetchall()

        # Search columns
        columns = cursor.execute(
            "SELECT c.table_name, c.column_name, c.data_type, c.data_length, "
            "c.nullable, t.column_count "
            "FROM db_columns c "
            "JOIN db_tables t ON c.table_name = t.table_name "
            "WHERE UPPER(c.column_name) LIKE ? "
            "ORDER BY t.column_count DESC LIMIT 30",
            (f'%{up}%',)
        ).fetchall()

        result = {}
        if tables:
            result["matching_tables"] = [
                {
                    "table_name": t['table_name'],
                    "column_count": t['column_count'],
                }
                for t in tables
            ]
        if columns:
            result["matching_columns"] = [
                {
                    "column_name": c['column_name'],
                    "table_name": c['table_name'],
                    "data_type": c['data_type'],
                    # "data_length": c['data_length'],
                    "nullable": c['nullable'] == 'Y',
                }
                for c in columns
            ]

        if not tables and not columns:
            return json.dumps({
                "error": f"未找到与 '{query}' 相关的表或字段"
            }, ensure_ascii=False, indent=2)

        return json.dumps(result, ensure_ascii=False, indent=2)

    def validate_api_usage(self, class_name: str, method_name: str = "",
                           param_count: int = -1) -> str:
        cursor = self.conn.cursor()
        cls = cursor.execute(
            "SELECT full_name FROM classes WHERE full_name = ? OR name = ?",
            (class_name, class_name)
        ).fetchone()
        if not cls:
            return json.dumps({
                "valid": False,
                "error": f"类 '{class_name}' 不存在"
            }, ensure_ascii=False, indent=2)
        if not method_name:
            return json.dumps({
                "valid": True,
                "class": cls['full_name'],
            }, ensure_ascii=False, indent=2)
        methods = cursor.execute(
            "SELECT name, params FROM methods "
            "WHERE class_id = (SELECT id FROM classes WHERE full_name = ?) "
            "AND name = ?",
            (cls['full_name'], method_name)
        ).fetchall()
        if not methods:
            return json.dumps({
                "valid": False,
                "class": cls['full_name'],
                "error": f"方法 '{method_name}' 不存在"
            }, ensure_ascii=False, indent=2)
        if param_count >= 0:
            matching = [m for m in methods
                        if len(m['params'].split(',')) == param_count
                        or (m['params'].strip() == '' and param_count == 0)]
            if not matching:
                return json.dumps({
                    "valid": False,
                    "class": cls['full_name'],
                    "method": method_name,
                    "error": f"存在 {len(methods)} 个重载，但没有一个参数个数为 {param_count}",
                    "available": [{"params": m['params']} for m in methods]
                }, ensure_ascii=False, indent=2)
        return json.dumps({
            "valid": True,
            "class": cls['full_name'],
            "method": method_name,
            "overloads": len(methods),
        }, ensure_ascii=False, indent=2)


class SchemaKnowledgeBase:
    """Query engine for Windchill database schema business knowledge.

    Reads from windchill_schema.db (built from PDMLink表结构说明.md).
    """

    def __init__(self, db_path: str):
        self.db_path = db_path
        self._conn = None

    @property
    def conn(self) -> sqlite3.Connection:
        if self._conn is None:
            if not os.path.exists(self.db_path):
                raise FileNotFoundError(
                    f"Schema database not found at {self.db_path}. "
                    "Run build_schema_db.py first."
                )
            self._conn = sqlite3.connect(self.db_path)
            self._conn.row_factory = sqlite3.Row
        return self._conn

    def explain_table(self, table_name: str) -> str:
        """查询表的完整业务信息，含所属模块、字段含义、关键说明"""
        cursor = self.conn.cursor()
        tbl = cursor.execute(
            "SELECT t.*, m.title as module_name, m.chapter_num "
            "FROM tables t JOIN modules m ON t.module_id = m.id "
            "WHERE UPPER(t.table_name) = UPPER(?)", (table_name,)
        ).fetchone()
        if not tbl:
            tbl = cursor.execute(
                "SELECT t.*, m.title as module_name, m.chapter_num "
                "FROM tables t JOIN modules m ON t.module_id = m.id "
                "WHERE UPPER(t.table_name) LIKE UPPER(?)", (f'%{table_name}%',)
            ).fetchone()
        if not tbl:
            return json.dumps({
                "error": f"未找到表 '{table_name}'",
                "hint": "使用 search_schema 搜索相关表"
            }, ensure_ascii=False, indent=2)

        cols = cursor.execute(
            "SELECT column_name, data_type, nullable, is_pk, description "
            "FROM columns WHERE table_id = ? ORDER BY id",
            (tbl['id'],)
        ).fetchall()

        result = {
            "table_name": tbl['table_name'],
            "module": f"{tbl['chapter_num']}、{tbl['module_name']}",
            "java_class": tbl['java_class'] or "",
            "description": tbl['description'] or "",
            "column_count": len(cols),
            "columns": [
                {
                    "column_name": c['column_name'],
                    "data_type": c['data_type'],
                    "nullable": c['nullable'],
                    "is_pk": bool(c['is_pk']),
                    "description": c['description'],
                }
                for c in cols
            ],
        }
        if tbl['key_notes']:
            result["key_business_notes"] = tbl['key_notes']

        return json.dumps(result, ensure_ascii=False, indent=2)

    def search_schema(self, query: str) -> str:
        """搜索表结构（表名、列名、业务描述、Java 类）"""
        cursor = self.conn.cursor()
        up = query.upper()

        tables = cursor.execute(
            "SELECT t.*, m.title as module_name, m.chapter_num "
            "FROM tables t JOIN modules m ON t.module_id = m.id "
            "WHERE UPPER(t.table_name) LIKE ? "
            "OR UPPER(t.java_class) LIKE ? "
            "OR UPPER(t.description) LIKE ? "
            "ORDER BY m.sort_order, t.id LIMIT 20",
            (f'%{up}%', f'%{up}%', f'%{up}%')
        ).fetchall()

        columns = cursor.execute(
            "SELECT c.column_name, c.data_type, c.description, "
            "t.table_name, m.title as module_name "
            "FROM columns c "
            "JOIN tables t ON c.table_id = t.id "
            "JOIN modules m ON t.module_id = m.id "
            "WHERE UPPER(c.column_name) LIKE ? "
            "OR UPPER(c.description) LIKE ? "
            "ORDER BY m.sort_order, t.id LIMIT 30",
            (f'%{up}%', f'%{up}%')
        ).fetchall()

        result = {}
        if tables:
            result["matching_tables"] = [
                {
                    "table_name": t['table_name'],
                    "module": f"{t['chapter_num']}、{t['module_name']}",
                    "java_class": t['java_class'],
                    "description": (t['description'] or "")[:100],
                }
                for t in tables
            ]
        if columns:
            result["matching_columns"] = [
                {
                    "column_name": c['column_name'],
                    "table_name": c['table_name'],
                    "data_type": c['data_type'],
                    "description": c['description'],
                }
                for c in columns
            ]

        if not tables and not columns:
            return json.dumps({
                "error": f"未找到与 '{query}' 相关的表或字段",
                "suggestion": "尝试中文关键词搜索，如 '物料'、'文档'、'生命周期'"
            }, ensure_ascii=False, indent=2)

        return json.dumps(result, ensure_ascii=False, indent=2)

    def search_queries(self, keyword: str = "") -> str:
        """搜索常用 SQL 查询模式"""
        cursor = self.conn.cursor()
        if keyword:
            up = keyword.upper()
            rows = cursor.execute(
                "SELECT id, title, description, sql_text "
                "FROM query_patterns "
                "WHERE UPPER(title) LIKE ? OR UPPER(description) LIKE ? "
                "OR UPPER(sql_text) LIKE ? "
                "ORDER BY sort_order",
                (f'%{up}%', f'%{up}%', f'%{up}%')
            ).fetchall()
        else:
            rows = cursor.execute(
                "SELECT id, title, description, sql_text "
                "FROM query_patterns ORDER BY sort_order"
            ).fetchall()

        if not rows:
            return json.dumps({
                "error": "未找到匹配的查询模式"
            }, ensure_ascii=False, indent=2)

        result = []
        for r in rows:
            entry = {
                "title": r['title'],
                "description": r['description'],
            }
            if r['sql_text']:
                entry["sql"] = r['sql_text']
            result.append(entry)

        return json.dumps(result, ensure_ascii=False, indent=2)

    def list_modules(self) -> str:
        """列出所有模块及其包含的表"""
        cursor = self.conn.cursor()
        modules = cursor.execute(
            "SELECT id, chapter_num, title, description FROM modules ORDER BY sort_order"
        ).fetchall()

        result = []
        for m in modules:
            tables = cursor.execute(
                "SELECT table_name, java_class FROM tables WHERE module_id = ? ORDER BY id",
                (m['id'],)
            ).fetchall()
            result.append({
                "module": f"{m['chapter_num']}、{m['title']}",
                "description": m['description'],
                "tables": [t['table_name'] for t in tables],
            })
        return json.dumps(result, ensure_ascii=False, indent=2)
