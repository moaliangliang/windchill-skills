"""
codebase_index.py — Scan Windchill customization codebase and build search index.

Usage: python codebase_index.py [--codebase PATH] [--output PATH]

Scans all .java, .xml, .jsp, .properties files, extracts metadata
(package, imports, class/interface names), and builds a SQLite FTS5 index.
"""

import os
import re
import sqlite3
import glob
import argparse
import hashlib


# ── Parsers ────────────────────────────────────────────────────

RE_PACKAGE = re.compile(r'^\s*package\s+([\w.]+)\s*;', re.MULTILINE)
RE_IMPORT = re.compile(r'^\s*import\s+([\w.*]+)\s*;', re.MULTILINE)
RE_CLASS_DECL = re.compile(
    r'(?:public\s+)?(?:abstract\s+|final\s+)?(?:class|interface|enum)\s+(\w+)'
)
RE_ANNOTATION = re.compile(r'@(\w+)')


def parse_java_file(filepath: str) -> dict:
    """Parse a .java file and extract metadata."""
    with open(filepath, 'r', encoding='utf-8', errors='replace') as f:
        content = f.read()

    pkg = ''
    pm = RE_PACKAGE.search(content)
    if pm:
        pkg = pm.group(1)

    imports = [m.group(1) for m in RE_IMPORT.finditer(content)]

    classes = [m.group(1) for m in RE_CLASS_DECL.finditer(content)]

    annotations = list(set(m.group(1) for m in RE_ANNOTATION.finditer(content)))

    return {
        'package': pkg,
        'imports': '\n'.join(imports),
        'classes': ', '.join(classes),
        'annotations': ', '.join(annotations),
        'content': content,
    }


def parse_xml_file(filepath: str) -> dict:
    """Parse an XML file for search indexing."""
    with open(filepath, 'r', encoding='utf-8', errors='replace') as f:
        content = f.read()

    # Extract action/class names from Windchill action models
    classes = re.findall(r'class="([\w.]+)"', content)
    actions = re.findall(r'name="(\w+)"', content)

    return {
        'package': '',
        'imports': '',
        'classes': ', '.join(classes + actions),
        'annotations': '',
        'content': content,
    }


def index_codebase(codebase_dir: str, db_path: str):
    """Scan codebase and build search index."""
    if not os.path.isdir(codebase_dir):
        print(f"Error: codebase directory not found: {codebase_dir}")
        return

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute("PRAGMA journal_mode=WAL;")

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS codebase_files (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            file_path TEXT NOT NULL UNIQUE,
            project TEXT NOT NULL,
            file_type TEXT NOT NULL,
            package TEXT DEFAULT '',
            classes TEXT DEFAULT '',
            imports TEXT DEFAULT '',
            annotations TEXT DEFAULT '',
            content_preview TEXT DEFAULT '',
            size_bytes INTEGER DEFAULT 0,
            content_hash TEXT DEFAULT ''
        );
    """)

    cursor.execute("""
        CREATE VIRTUAL TABLE IF NOT EXISTS codebase_fts USING fts5(
            file_path, project, package, classes, imports, annotations, content_preview
        );
    """)

    # Walk the codebase
    extensions = {
        '.java': parse_java_file,
        '.xml': parse_xml_file,
        '.jsp': lambda f: {'package': '', 'imports': '', 'classes': '',
                           'annotations': '', 'content': open(f, 'r', encoding='utf-8', errors='replace').read()},
        '.properties': lambda f: {'package': '', 'imports': '', 'classes': '',
                                  'annotations': '', 'content': open(f, 'r', encoding='utf-8', errors='replace').read()},
        '.py': parse_java_file,  # Similar structure
    }

    # Delete existing FTS entries for this codebase (if re-indexing)
    cursor.execute("DELETE FROM codebase_fts;")

    file_count = 0
    for root, dirs, files in os.walk(codebase_dir):
        # Skip .git, target, build directories
        dirs[:] = [d for d in dirs if d not in ('.git', 'target', 'build', 'classes')]

        for fname in files:
            ext = os.path.splitext(fname)[1].lower()
            if ext not in extensions:
                continue

            filepath = os.path.join(root, fname)
            relpath = os.path.relpath(filepath, codebase_dir)

            # Determine project name (first subdirectory of codebase root)
            # e.g., export_cad/src/... -> export_cad
            parts = relpath.split(os.sep)
            project = parts[0] if len(parts) > 1 else 'root'

            parser = extensions[ext]
            try:
                meta = parser(filepath)
            except Exception as e:
                print(f"  Warning: failed to parse {relpath}: {e}")
                continue

            file_size = os.path.getsize(filepath)
            content_hash = hashlib.md5(meta['content'].encode('utf-8')).hexdigest()

            content_preview = meta['content'][:5000]  # Store first 5000 chars

            cursor.execute("""
                INSERT OR REPLACE INTO codebase_files
                    (file_path, project, file_type, package, classes,
                     imports, annotations, content_preview, size_bytes, content_hash)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                relpath, project, ext.lstrip('.'),
                meta['package'], meta['classes'],
                meta['imports'], meta['annotations'],
                content_preview, file_size, content_hash,
            ))

            cursor.execute("""
                INSERT INTO codebase_fts(rowid, file_path, project, package,
                                         classes, imports, annotations,
                                         content_preview)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                cursor.lastrowid, relpath, project,
                meta['package'], meta['classes'],
                meta['imports'], meta['annotations'],
                content_preview,
            ))

            file_count += 1
    conn.commit()
    conn.close()

    print(f"Indexed {file_count} files from {codebase_dir}")
    print(f"Database saved to {db_path}")


def search_codebase(db_path: str, query: str, file_type: str = '',
                    project: str = '', limit: int = 10) -> str:
    """Search the codebase index.

    Args:
        query: Search keywords
        file_type: Filter by type (java, xml, jsp, properties)
        project: Filter by project name
        limit: Max results
    Returns:
        JSON string with search results
    """
    import json

    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    where_clauses = []
    params = []

    if file_type:
        where_clauses.append("cf.file_type = ?")
        params.append(file_type)

    if project:
        where_clauses.append("cf.project = ?")
        params.append(project)

    where_sql = " AND ".join(where_clauses) if where_clauses else "1=1"

    # Try FTS5 first
    try:
        # Sanitize query for FTS5 (same as knowledge_base.py)
        safe_query = re.sub(r'[.()\[\]{}]', ' ', query)
        safe_query = ' '.join(safe_query.split())
        if ' ' in safe_query:
            safe_query = f'"{safe_query}"'

        rows = cursor.execute(f"""
            SELECT cf.file_path, cf.project, cf.file_type, cf.package,
                   cf.classes, cf.annotations, cf.content_preview, rank
            FROM codebase_fts fts
            JOIN codebase_files cf ON fts.rowid = cf.id
            WHERE codebase_fts MATCH ? AND {where_sql}
            ORDER BY rank LIMIT ?
        """, (safe_query, *params, limit)).fetchall()

    except Exception:
        rows = []

    if not rows:
        # Fallback: LIKE search
        like_query = f'%{query}%'
        rows = cursor.execute(f"""
            SELECT cf.file_path, cf.project, cf.file_type, cf.package,
                   cf.classes, cf.annotations, cf.content_preview, 0 as rank
            FROM codebase_files cf
            WHERE (cf.file_path LIKE ? OR cf.package LIKE ? OR cf.classes LIKE ?
                   OR cf.content_preview LIKE ?)
              AND {where_sql}
            LIMIT ?
        """, (like_query, like_query, like_query, like_query, *params, limit)).fetchall()

    conn.close()

    if not rows:
        return json.dumps({
            "error": f"未在代码库中找到与 '{query}' 相关的结果",
            "suggestion": "尝试更短的搜索词，如 'WTPart'、'ActionDelegate'"
        }, ensure_ascii=False, indent=2)

    results = []
    for r in rows:
        preview = r['content_preview'][:500] if r['content_preview'] else ''
        # Find the matching part if possible
        if query.lower() in preview.lower():
            idx = preview.lower().index(query.lower())
            start = max(0, idx - 100)
            end = min(len(preview), idx + len(query) + 150)
            snippet = ('...' if start > 0 else '') + preview[start:end] + ('...' if end < len(preview) else '')
        else:
            snippet = preview[:200] + '...' if len(preview) > 200 else preview

        results.append({
            "file": r['file_path'],
            "project": r['project'],
            "type": r['file_type'],
            "package": r['package'],
            "classes": r['classes'],
            "annotations": r['annotations'],
            "snippet": snippet,
        })

    return json.dumps({
        "query": query,
        "total": len(results),
        "files": results,
    }, ensure_ascii=False, indent=2)


def main():
    parser = argparse.ArgumentParser(description='Build codebase search index')
    parser.add_argument('--codebase', default='',
                        help='Path to codebase directory')
    parser.add_argument('--output', default='data/codebase_index.db',
                        help='Output SQLite database path')
    args = parser.parse_args()

    script_dir = os.path.dirname(os.path.abspath(__file__))

    # Resolve codebase path
    codebase_dir = args.codebase
    if not codebase_dir:
        # Try to find it relative to project root
        candidates = [
            os.path.join(os.path.dirname(script_dir), 'customization'),
            os.path.join(os.path.dirname(os.path.dirname(script_dir)), 'customization'),
        ]
        for c in candidates:
            if os.path.isdir(c):
                codebase_dir = c
                break

    if not codebase_dir or not os.path.isdir(codebase_dir):
        print(f"Error: codebase directory not found. Use --codebase to specify.")
        print(f"Searched: {[c for c in candidates if os.path.isdir(c)] or 'no candidates'}")
        return

    output_path = args.output
    if not os.path.isabs(output_path):
        output_path = os.path.join(script_dir, output_path)
    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    print(f"Codebase: {codebase_dir}")
    print(f"Output:   {output_path}")
    index_codebase(codebase_dir, output_path)


if __name__ == '__main__':
    main()
