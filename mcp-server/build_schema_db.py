"""
build_schema_db.py — 从 PDMLink表结构说明.md 解析业务语义，构建 windchill_schema.db

用法: python build_schema_db.py
输出: data/windchill_schema.db
"""
import re
import os
import sqlite3
import sys

PACKAGE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(PACKAGE_DIR, "data")
DOC_PATH = os.path.join(os.path.dirname(PACKAGE_DIR), "doc", "PDMLink表结构说明.md")
DB_PATH = os.path.join(DATA_DIR, "windchill_schema.db")


def parse_markdown(filepath: str):
    """Parse the markdown document and return structured data."""
    with open(filepath, "r", encoding="utf-8") as f:
        text = f.read()

    # Split into chapters by ## headings (but skip the very first title #)
    # Find all ## chapters
    modules = []
    tables = []
    columns = []
    query_patterns = []

    # Split by ## (level-2 headings) — these are modules
    chapter_pattern = re.compile(r"^##\s+(.+)$", re.MULTILINE)
    chapter_matches = list(chapter_pattern.finditer(text))

    current_module = None
    current_table = None
    in_query_section = False
    query_section_start = 0
    query_counter = 0

    for i, match in enumerate(chapter_matches):
        chapter_title = match.group(1).strip()
        chapter_start = match.end()
        chapter_end = chapter_matches[i + 1].start() if i + 1 < len(chapter_matches) else len(text)
        chapter_text = text[chapter_start:chapter_end]

        # Detect 常用查询模式 — handle separately
        if "常用查询模式" in chapter_title:
            in_query_section = True
            query_section_start = chapter_start
            break

        # Parse chapter number and title
        # Format: "一、Part 管理" or "Part 管理"
        chapter_num = ""
        title = chapter_title
        ch_match = re.match(r"([一二三四五六七八九十]+)[、.．]\s*(.+)", chapter_title)
        if ch_match:
            chapter_num = ch_match.group(1)
            title = ch_match.group(2)

        # Get description (first paragraph after heading)
        desc_match = re.search(r"^(.*?)(?=\n###|\n---|$)", chapter_text, re.DOTALL)
        description = desc_match.group(1).strip() if desc_match else ""
        # Clean up: remove footnote references, normalize whitespace
        description = re.sub(r'\[\^footnote\d+\]', '', description).strip()

        current_module = {
            "chapter_num": chapter_num,
            "title": title,
            "description": description,
            "sort_order": i + 1,
        }
        modules.append(current_module)

        # Parse tables within this chapter
        # Find all ### level-3 headings (tables)
        table_heading_pattern = re.compile(r"^###\s+\d+\.\s+(.+)$", re.MULTILINE)
        table_matches = list(table_heading_pattern.finditer(chapter_text))

        prev_table_end = 0
        for j, tm in enumerate(table_matches):
            table_header = tm.group(1).strip()
            table_start = tm.end()
            table_end = table_matches[j + 1].start() if j + 1 < len(table_matches) else len(chapter_text)
            table_section = chapter_text[table_start:table_end]

            # Parse table name and description
            # Format: "WTPART — Part 迭代实例表" or "WTPART Part 迭代实例表"
            table_name = ""
            table_desc = ""
            t_match = re.match(r"(\w+)\s*(?:[—\-]|–)\s*(.+)", table_header)
            if t_match:
                table_name = t_match.group(1)
                table_desc = t_match.group(2).strip()
            else:
                # Try just first word as table name
                parts = table_header.split(None, 1)
                if parts:
                    table_name = parts[0]
                    table_desc = parts[1] if len(parts) > 1 else ""

            # Get Java class
            java_class = ""
            jc_match = re.search(r"对应 Java 类[：:]\s*`([^`]+)`", table_section)
            if jc_match:
                java_class = jc_match.group(1)

            # Get extended description (text before the markdown table)
            # Find the markdown table
            md_table_match = re.search(r"\|(.+)\|", table_section)
            pre_table_text = table_section
            if md_table_match:
                pre_table_text = table_section[:md_table_match.start()].strip()

            # Extract description from pre-table text (skip Java class line)
            desc_lines = []
            for line in pre_table_text.split('\n'):
                line = line.strip()
                if not line or line.startswith("对应 Java 类"):
                    continue
                desc_lines.append(line)
            extended_desc = " ".join(desc_lines)
            extended_desc = re.sub(r'\[\^footnote\d+\]', '', extended_desc).strip()

            full_desc = table_desc
            if extended_desc and extended_desc != table_desc:
                full_desc = extended_desc

            # Get key business field notes (the "关键业务字段说明" section)
            key_notes = ""
            kn_match = re.search(r"\*\*关键业务字段说明\*\*(.*?)(?=\n###|\n---|$)", table_section, re.DOTALL)
            if kn_match:
                key_notes = kn_match.group(1).strip()

            current_table = {
                "table_name": table_name,
                "module_id": len(modules),  # 1-based
                "java_class": java_class,
                "description": full_desc,
                "key_notes": key_notes,
            }
            tables.append(current_table)

            # Parse markdown table for columns
            # The table starts after the separator line (|---|)
            table_lines = table_section.split('\n')
            in_table = False
            in_header_sep = False
            header_cols = []
            for line in table_lines:
                line_stripped = line.strip()
                if line_stripped.startswith('|') and line_stripped.endswith('|'):
                    cells = [c.strip() for c in line_stripped.split('|')]
                    cells = [c for c in cells if c]  # Remove empty first/last

                    if not in_table:
                        # This is the header
                        header_cols = cells
                        in_table = True
                        in_header_sep = True
                        continue

                    if in_header_sep:
                        # Skip separator line (|---|---|)
                        in_header_sep = False
                        continue

                    # Data row
                    if not header_cols:
                        continue

                    col_map = {}
                    for idx, cell in enumerate(cells):
                        if idx < len(header_cols):
                            col_map[header_cols[idx]] = cell

                    col_name = col_map.get("列名", "")
                    data_type = col_map.get("类型", "")
                    nullable_raw = col_map.get("空值", "")
                    desc_raw = col_map.get("说明", "")

                    if not col_name:
                        continue

                    # Clean column name (remove bold markers)
                    col_name_clean = col_name.replace("**", "").strip()
                    desc_clean = desc_raw.replace("**", "").strip()
                    nullable_clean = nullable_raw.strip()
                    is_pk = 1 if "主键" in desc_raw else 0

                    # Normalize nullable
                    if nullable_clean == "NOT NULL":
                        nullable_norm = "NOT NULL"
                    elif nullable_clean == "Y" or nullable_clean == "":
                        nullable_norm = "Y"
                    else:
                        nullable_norm = nullable_clean

                    columns.append({
                        "table_name": table_name,
                        "column_name": col_name_clean,
                        "data_type": data_type,
                        "nullable": nullable_norm,
                        "is_pk": is_pk,
                        "description": desc_clean,
                    })

    # Parse query patterns section
    if in_query_section:
        query_text = text[query_section_start:]
        # Find all ### level-3 headings = query patterns
        query_heading_pattern = re.compile(r"^###\s+\d+\.\s+(.+)$", re.MULTILINE)
        query_matches = list(query_heading_pattern.finditer(query_text))

        for k, qm in enumerate(query_matches):
            query_title = qm.group(1).strip()
            q_start = qm.end()
            q_end = query_matches[k + 1].start() if k + 1 < len(query_matches) else len(query_text)
            q_section = query_text[q_start:q_end]

            # Get description (text before ```sql)
            desc_text = ""
            sql_text = ""
            sql_match = re.search(r"```sql\s*\n(.*?)```", q_section, re.DOTALL)
            if sql_match:
                sql_text = sql_match.group(1).strip()
                # Description is everything before ```sql
                before_sql = q_section[:sql_match.start()].strip()
                desc_text = re.sub(r'\[\^footnote\d+\]', '', before_sql).strip()
            else:
                desc_text = q_section.strip()

            query_patterns.append({
                "title": query_title,
                "description": desc_text,
                "sql_text": sql_text,
                "sort_order": k + 1,
            })

    return modules, tables, columns, query_patterns


def create_database(db_path, modules, tables, columns, query_patterns):
    """Create SQLite database with the parsed data."""
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON")

    conn.executescript("""
        CREATE TABLE IF NOT EXISTS modules (
            id          INTEGER PRIMARY KEY,
            chapter_num TEXT,
            title       TEXT NOT NULL,
            description TEXT,
            sort_order  INTEGER
        );

        CREATE TABLE IF NOT EXISTS tables (
            id          INTEGER PRIMARY KEY,
            table_name  TEXT NOT NULL UNIQUE,
            module_id   INTEGER REFERENCES modules(id),
            java_class  TEXT,
            description TEXT,
            key_notes   TEXT
        );

        CREATE TABLE IF NOT EXISTS columns (
            id          INTEGER PRIMARY KEY,
            table_id    INTEGER REFERENCES tables(id),
            column_name TEXT NOT NULL,
            data_type   TEXT,
            nullable    TEXT,
            is_pk       INTEGER DEFAULT 0,
            description TEXT
        );

        CREATE TABLE IF NOT EXISTS query_patterns (
            id          INTEGER PRIMARY KEY,
            title       TEXT NOT NULL,
            description TEXT,
            sql_text    TEXT NOT NULL,
            sort_order  INTEGER
        );

        CREATE INDEX IF NOT EXISTS idx_tables_module ON tables(module_id);
        CREATE INDEX IF NOT EXISTS idx_columns_table ON columns(table_id);
        CREATE INDEX IF NOT EXISTS idx_tables_name ON tables(table_name);
    """)

    # Insert modules
    for m in modules:
        conn.execute(
            "INSERT INTO modules (chapter_num, title, description, sort_order) VALUES (?, ?, ?, ?)",
            (m["chapter_num"], m["title"], m["description"], m["sort_order"])
        )

    # Insert tables and columns
    for t in tables:
        conn.execute(
            "INSERT INTO tables (table_name, module_id, java_class, description, key_notes) VALUES (?, ?, ?, ?, ?)",
            (t["table_name"], t["module_id"], t["java_class"], t["description"], t["key_notes"])
        )

    # Build a map: table_name -> table_id
    table_id_map = {}
    for row in conn.execute("SELECT id, table_name FROM tables").fetchall():
        table_id_map[row[1]] = row[0]

    for c in columns:
        tid = table_id_map.get(c["table_name"])
        if tid:
            conn.execute(
                "INSERT INTO columns (table_id, column_name, data_type, nullable, is_pk, description) VALUES (?, ?, ?, ?, ?, ?)",
                (tid, c["column_name"], c["data_type"], c["nullable"], c["is_pk"], c["description"])
            )

    # Insert query patterns
    for q in query_patterns:
        conn.execute(
            "INSERT INTO query_patterns (title, description, sql_text, sort_order) VALUES (?, ?, ?, ?)",
            (q["title"], q["description"], q["sql_text"], q["sort_order"])
        )

    conn.commit()

    # Verify
    m_cnt = conn.execute("SELECT COUNT(*) FROM modules").fetchone()[0]
    t_cnt = conn.execute("SELECT COUNT(*) FROM tables").fetchone()[0]
    c_cnt = conn.execute("SELECT COUNT(*) FROM columns").fetchone()[0]
    q_cnt = conn.execute("SELECT COUNT(*) FROM query_patterns").fetchone()[0]

    conn.close()
    return m_cnt, t_cnt, c_cnt, q_cnt


def main():
    if not os.path.exists(DOC_PATH):
        print(f"[错误] 文档未找到: {DOC_PATH}")
        sys.exit(1)

    print(f"解析文档: {DOC_PATH}")
    modules, tables, columns, query_patterns = parse_markdown(DOC_PATH)

    print(f"  模块: {len(modules)}")
    print(f"  表:   {len(tables)}")
    print(f"  列:   {len(columns)}")
    print(f"  查询: {len(query_patterns)}")

    print(f"\n创建数据库: {DB_PATH}")
    m, t, c, q = create_database(DB_PATH, modules, tables, columns, query_patterns)
    print(f"  写入: {m} 模块, {t} 表, {c} 列, {q} 个查询模式")
    print("完成。")


if __name__ == "__main__":
    main()
