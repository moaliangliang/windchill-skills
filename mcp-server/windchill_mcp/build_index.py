"""
build_index.py — Parse Windchill API package txt files into SQLite FTS5 database.

支持两种输入格式：
  1. 传统 javap 格式（仅签名，无方法体）
  2. CFR 反编译格式（含完整方法体）

Usage:
  python build_index.py [--data-dir PATH]
  python build_index.py --data-dir ./decompiled --with-bodies
"""

import re
import os
import sqlite3
import glob
import argparse

# ── Regex patterns ──────────────────────────────────────────────

RE_CLASS = re.compile(
    r'^\s*(?:public\s+)?(?:abstract\s+|final\s+)?(?:static\s+)?'
    r'(class|interface|enum|@interface)\s+'
    r'([\w.]+)'
    r'(?:\s*<\s*[\w,\s<>?]+>)?'  # generic params
    r'(?:\s+extends\s+([\w.,\s<>?]+(?:\s*\[[\s\w.,<>?]+\])*))?'
    r'(?:\s+implements\s+([\w.,\s<>?]+(?:\s*\[[\s\w.,<>?]+\])*))?'
    r'\s*\{$'
)

# Matches method declarations like:
#   public void setName(String name) [throws Exception] {
#   protected static final String getValue(int x, int y);
RE_METHOD_START = re.compile(
    r'^\s*(?:(?:public|protected|private)\s+)?'
    r'(?:(?:static|abstract|final|synchronized|native)\s+)*'
    r'(?:<[\w,\s<>?]+>\s+)?'  # generic type params
    r'([\w\[\].<>?]+(?:\s*\[\])*(?:\.\.\.)?)\s+'   # return type (could have generics)
    r'(\w+)\s*'                                      # method name
    r'\(([^)]*)\)'                                   # params
    r'(?:\s+throws\s+([^{;]+))?'                     # throws
    r'\s*([{;])'                                     # body start or end
)

# Matches field declarations like:
#   public static final String NAME = "foo";
RE_FIELD = re.compile(
    r'^\s*(?:(?:public|protected|private)\s+)?'
    r'(?:(?:static|final|transient|volatile)\s+)*'
    r'((?:[\w.]+(?:\s*\[\])*(?:\s*<[\w\s,.\]\[\]<>?]+>)?\s+)+[\w.]+(?:\[\])?)\s+'  # type
    r'(\w+)\s*'                                      # name
    r'(?:=\s*[^;{]*)?\s*;'                           # optional init
)

# Matches enum constants like: VALUE1, VALUE2;
RE_ENUM_CONST = re.compile(r'^\s*([\w]+)\s*(?:\([^)]*\))?\s*(?:,|;|$)')


def extract_class_signature(line: str) -> dict | None:
    """Extract class info from class declaration header line."""
    m = RE_CLASS.match(line)
    if not m:
        return None
    kind = m.group(1)
    full_name = m.group(2)
    extends_str = m.group(3)
    implements_str = m.group(4)
    last_dot = full_name.rfind('.')
    package = full_name[:last_dot] if last_dot >= 0 else ''
    simple_name = full_name[last_dot + 1:] if last_dot >= 0 else full_name
    return {
        'full_name': full_name,
        'package': package,
        'simple_name': simple_name,
        'kind': kind,
        'is_abstract': 'abstract' in line,
        'is_interface': kind == 'interface',
        'extends': extends_str.strip() if extends_str else '',
        'implements': implements_str.strip() if implements_str else '',
        'header': line.strip(),
    }


def parse_class_block(block_text: str) -> dict | None:
    """Parse a class block into structured data.

    兼容两种格式：
      - javap (方法后无 body)
      - CFR (方法体完整保留)
    """
    lines = block_text.strip().split('\n')
    if not lines:
        return None

    # Find class declaration line
    class_info = None
    header_idx = -1
    for i, line in enumerate(lines):
        stripped = line.strip()
        # Skip annotations
        if stripped.startswith('@') or stripped.startswith('//'):
            continue
        # Skip empty lines
        if not stripped:
            continue
        ci = extract_class_signature(stripped)
        if ci:
            class_info = ci
            header_idx = i
            break

    if not class_info:
        return None

    # Parse methods and fields from the body
    body = '\n'.join(lines[header_idx:])
    methods, fields = parse_class_body(body, class_info)

    return {
        'full_name': class_info['full_name'],
        'package': class_info['package'],
        'simple_name': class_info['simple_name'],
        'kind': class_info['kind'],
        'is_abstract': class_info['is_abstract'],
        'is_interface': class_info['is_interface'],
        'extends': class_info['extends'],
        'implements': class_info['implements'],
        'header': class_info['header'],
        'raw_text': block_text.strip(),
        'methods': methods,
        'fields': fields,
    }


def parse_class_body(body: str, class_info: dict) -> tuple[list, list]:
    """Parse method and field declarations from class body."""
    methods = []
    fields = []
    simple_name = class_info['simple_name']

    # Strip the class declaration line itself
    # Work with the content between the first { and matching }
    brace_start = body.find('{')
    if brace_start < 0:
        return methods, fields

    # Extract body between outer braces
    depth = 0
    body_start = -1
    for i in range(len(body)):
        if body[i] == '{':
            if depth == 0 and i >= brace_start:
                body_start = i + 1
            depth += 1
        elif body[i] == '}':
            depth -= 1
            if depth == 0 and body_start >= 0:
                body_content = body[body_start:i]
                break
    else:
        body_content = body[brace_start + 1:]

    # Now parse the body content line by line
    # We need to track: are we inside a method body?
    in_method = False
    current_method = None
    method_brace_depth = 0
    method_body_lines = []

    lines = body_content.split('\n')
    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        # Skip blank lines and annotations/comments inside method body
        if in_method:
            method_body_lines.append(line)
            method_brace_depth += line.count('{') - line.count('}')
            if method_brace_depth <= 0:
                # End of method body
                current_method['body'] = '\n'.join(method_body_lines)
                methods.append(current_method)
                in_method = False
                current_method = None
                method_body_lines = []
            i += 1
            continue

        if not stripped or stripped.startswith('@') or stripped.startswith('//') or stripped.startswith('/*') or stripped.startswith('*'):
            i += 1
            continue

        # Check for enum constant
        ec = RE_ENUM_CONST.match(stripped)
        if ec and class_info['kind'] == 'enum':
            # It's an enum constant, skip
            if stripped.endswith(';') or stripped.rstrip().endswith(';'):
                i += 1
                continue
            # Enum constant with body
            if '{' in stripped:
                # Find matching }
                depth = 1
                j = i + 1
                while j < len(lines) and depth > 0:
                    depth += lines[j].count('{')
                    depth -= lines[j].count('}')
                    j += 1
                i = j
                continue
            i += 1
            continue

        # Check for field
        fm = RE_FIELD.match(stripped)
        if fm:
            field_type = fm.group(1).strip()
            field_name = fm.group(2)
            fields.append({
                'type': field_type,
                'name': field_name,
                'signature': stripped,
            })
            i += 1
            continue

        # Check for method
        mm = RE_METHOD_START.match(stripped)
        if mm:
            ret_type = mm.group(1).strip()
            m_name = mm.group(2)
            params = mm.group(3)
            exceptions = (mm.group(4) or '').strip()
            delimiter = mm.group(5)
            is_constructor = (m_name == simple_name or m_name == class_info['full_name'].split('.')[-1])
            is_static = 'static' in stripped
            is_abstract = 'abstract' in stripped
            is_native = 'native' in stripped

            method = {
                'name': m_name,
                'return_type': ret_type,
                'params': params,
                'exceptions': exceptions,
                'is_constructor': is_constructor,
                'is_static': is_static,
                'body': '',
                'signature': stripped,
            }

            if delimiter == ';':
                # No body (abstract, native, or javap format)
                methods.append(method)
                i += 1
                continue
            elif delimiter == '{':
                # Has body
                current_method = method
                in_method = True
                method_brace_depth = 1
                # The rest of this line after { is part of the body
                rest = line[line.index('{') + 1:]
                method_body_lines = [rest] if rest else []
                # Check if body ends on same line
                if '}' in rest:
                    method_brace_depth += rest.count('{') - rest.count('}')
                    if method_brace_depth <= 0:
                        current_method['body'] = rest[:rest.rindex('}')]
                        methods.append(current_method)
                        in_method = False
                        current_method = None
                        method_body_lines = []
                i += 1
                continue

        # Skip inner class/anonymous class blocks (they have class/enum/interface keywords)
        if any(kw in stripped for kw in ['class ', 'interface ', 'enum ', '@interface ']):
            # Find matching closing brace
            inner_start = line.find('{')
            if inner_start >= 0:
                depth = 1 + line[inner_start + 1:].count('{') - line[inner_start + 1:].count('}')
                j = i + 1
                while j < len(lines) and depth > 0:
                    depth += lines[j].count('{') - lines[j].count('}')
                    j += 1
                i = j
                continue

        # Skip static initializers, etc.
        if stripped.startswith('static ') or stripped.startswith('{'):
            if '{' in stripped:
                # Static block
                depth = stripped.count('{') - stripped.count('}')
                j = i + 1
                while j < len(lines) and depth > 0:
                    depth += lines[j].count('{') - lines[j].count('}')
                    j += 1
                i = j
                continue

        i += 1

    # If we were in a method that didn't close properly, add it anyway
    if in_method and current_method:
        current_method['body'] = '\n'.join(method_body_lines)
        methods.append(current_method)

    return methods, fields


def parse_file(filepath: str) -> list[dict]:
    """Parse a single txt file into a list of class dicts."""
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()

    # Split at "Compiled from" markers
    blocks = re.split(r'Compiled from "[^"]*"\n', content)
    classes = []
    for block in blocks:
        block = block.strip()
        if not block or block.startswith('//') or block.startswith('='):
            continue
        parsed = parse_class_block(block)
        if parsed:
            classes.append(parsed)
    return classes


def create_database(db_path: str, classes: list[dict], with_bodies: bool = False):
    """Create or update the SQLite database with class info."""
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute("PRAGMA journal_mode=WAL;")

    # ── Classes table ──
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS classes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            package TEXT NOT NULL,
            name TEXT NOT NULL,
            full_name TEXT NOT NULL UNIQUE,
            kind TEXT DEFAULT 'class',
            is_abstract INTEGER DEFAULT 0,
            is_interface INTEGER DEFAULT 0,
            extends TEXT DEFAULT '',
            implements TEXT DEFAULT '',
            header TEXT DEFAULT '',
            source_file TEXT DEFAULT ''
        );
    """)

    cursor.execute("""
        CREATE VIRTUAL TABLE IF NOT EXISTS classes_fts USING fts5(
            full_name, name, package, header, extends, implements,
            content='classes', content_rowid='id'
        );
    """)

    # ── Methods table ──
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS methods (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            class_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            return_type TEXT DEFAULT '',
            params TEXT DEFAULT '',
            exceptions TEXT DEFAULT '',
            is_constructor INTEGER DEFAULT 0,
            is_static INTEGER DEFAULT 0,
            signature TEXT DEFAULT '',
            FOREIGN KEY (class_id) REFERENCES classes(id)
        );
    """)

    cursor.execute("""
        CREATE VIRTUAL TABLE IF NOT EXISTS methods_fts USING fts5(
            name, return_type, params, signature,
            content='methods', content_rowid='id'
        );
    """)

    # ── Method bodies table (only when --with-bodies) ──
    if with_bodies:
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS method_bodies (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                method_id INTEGER NOT NULL UNIQUE,
                body_text TEXT NOT NULL,
                FOREIGN KEY (method_id) REFERENCES methods(id)
            );
        """)
        cursor.execute("""
            CREATE VIRTUAL TABLE IF NOT EXISTS method_bodies_fts USING fts5(
                body_text,
                content='method_bodies', content_rowid='id'
            );
        """)

    # ── Fields table ──
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS fields (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            class_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            type TEXT DEFAULT '',
            signature TEXT DEFAULT '',
            FOREIGN KEY (class_id) REFERENCES classes(id)
        );
    """)

    # ── Insert data ──
    for cls in classes:
        cursor.execute("""
            INSERT OR IGNORE INTO classes
                (package, name, full_name, kind, is_abstract, is_interface,
                 extends, implements, header, source_file)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            cls['package'], cls['simple_name'], cls['full_name'],
            cls['kind'], 1 if cls['is_abstract'] else 0,
            1 if cls['is_interface'] else 0,
            cls['extends'], cls['implements'], cls['header'],
            cls.get('source_file', ''),
        ))

        row = cursor.execute(
            "SELECT id FROM classes WHERE full_name = ?", (cls['full_name'],)
        ).fetchone()
        if not row:
            continue
        class_id = row[0]

        # Delete existing methods for this class (so re-indexing works)
        if with_bodies:
            cursor.execute("""
                DELETE FROM method_bodies WHERE method_id IN
                (SELECT id FROM methods WHERE class_id = ?)
            """, (class_id,))
        cursor.execute("DELETE FROM methods WHERE class_id = ?", (class_id,))
        cursor.execute("DELETE FROM fields WHERE class_id = ?", (class_id,))

        for m in cls['methods']:
            if not m['name']:
                continue
            cursor.execute("""
                INSERT INTO methods
                    (class_id, name, return_type, params, exceptions,
                     is_constructor, is_static, signature)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                class_id, m['name'], m['return_type'], m['params'],
                m['exceptions'], 1 if m['is_constructor'] else 0,
                1 if m['is_static'] else 0, m['signature'],
            ))

            if with_bodies and m.get('body'):
                method_id = cursor.lastrowid
                cursor.execute("""
                    INSERT INTO method_bodies (method_id, body_text)
                    VALUES (?, ?)
                """, (method_id, m['body']))

        for f in cls['fields']:
            cursor.execute("""
                INSERT INTO fields (class_id, name, type, signature)
                VALUES (?, ?, ?, ?)
            """, (class_id, f['name'], f['type'], f['signature']))

    cursor.execute("INSERT INTO classes_fts(classes_fts) VALUES('rebuild');")
    cursor.execute("INSERT INTO methods_fts(methods_fts) VALUES('rebuild');")
    if with_bodies:
        cursor.execute("INSERT INTO method_bodies_fts(method_bodies_fts) VALUES('rebuild');")

    conn.commit()
    conn.close()
    print(f"插入 {len(classes)} 个类到 {db_path}")
    if with_bodies:
        body_count = cursor.execute(
            "SELECT COUNT(*) FROM method_bodies"
        ).fetchone()[0] if False else sum(
            1 for cls in classes for m in cls['methods'] if m.get('body')
        )
        print(f"  (其中 {body_count} 个方法包含实现体)")


def normalize_class_declaration(source: str) -> str:
    """Join multi-line class/interface declarations into a single line.

    CFR 0.152 会把 class 声明拆成：
      public abstract class Foo
      extends Bar
      implements Baz, ... {
    合并为单行以便后续正则匹配。
    """
    lines = source.split('\n')
    result = []
    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.rstrip()

        # 检查是否在 class/interface/enum 声明块中
        if re.match(
            r'^\s*(?:(?:public|protected|private)\s+)?'
            r'(?:abstract\s+|final\s+|static\s+)*'
            r'(?:class|interface|enum|@interface)\s',
            stripped,
        ):
            combined = stripped
            i += 1
            while i < len(lines):
                nxt = lines[i].rstrip()
                # 遇到 { 说明声明结束
                if '{' in nxt:
                    idx = nxt.index('{')
                    prefix = nxt[:idx].strip()
                    if prefix:
                        combined += ' ' + prefix
                    combined += ' {'
                    rest = nxt[idx + 1:].strip()
                    if rest:
                        result.append(combined)
                        result.append(rest)
                    else:
                        result.append(combined)
                    i += 1
                    break
                # 跳过空行和注释
                if nxt and not nxt.startswith('*') and not nxt.startswith('/*') and not nxt.startswith('//'):
                    combined += ' ' + nxt
                i += 1
        else:
            result.append(line)
            i += 1

    return '\n'.join(result)


def parse_java_source_dir(src_dir: str) -> list[dict]:
    """Parse a directory of raw .java files (CFR output) into class dicts.

    Each .java file is treated as a single source, normalized to match
    our parser's expected format.
    """
    java_files = glob.glob(os.path.join(src_dir, "**", "*.java"), recursive=True)
    if not java_files:
        return []

    classes = []
    for jf in sorted(java_files):
        rel_path = os.path.relpath(jf, src_dir)
        with open(jf, "r", encoding="utf-8", errors="replace") as f:
            source = f.read()

        # 先规范化多行 class 声明
        normalized = normalize_class_declaration(source)
        # 只移除 import 行，保留 package 行（解析类需要从中提取包名）
        body = re.sub(r'^import\s+static\s+[^;]+;\s*', '', normalized, flags=re.MULTILINE)
        body = re.sub(r'^import\s+[^;]+;\s*', '', body, flags=re.MULTILINE)
        body = body.strip()

        if not body:
            continue

        parsed = parse_class_block(body)
        if parsed:
            parsed['source_file'] = rel_path
            # 如果包名为空，尝试从 package 行提取
            if not parsed.get('package'):
                pkg_match = re.search(r'^package\s+([^;]+);', normalized, re.MULTILINE)
                if pkg_match:
                    parsed['package'] = pkg_match.group(1).strip()
                    parsed['full_name'] = f"{parsed['package']}.{parsed['simple_name']}"
            classes.append(parsed)

    return classes


def main():
    parser = argparse.ArgumentParser(description='Build Windchill API knowledge base')
    parser.add_argument('--data-dir', default='windchill_api_packages',
                        help='Directory containing *.txt API package files')
    parser.add_argument('--output', default='data/windchill_api.db',
                        help='Output SQLite database path')
    parser.add_argument('--with-bodies', action='store_true',
                        help='解析方法体（CFR 反编译格式）')
    parser.add_argument('--source-dir',
                        help='单个 txt 或目录（替代 --data-dir 的精确指定）')
    parser.add_argument('--from-java',
                        help='原始 Java 源文件目录（CFR 反编译输出），自动转为 txt 并导入')
    args = parser.parse_args()

    script_dir = os.path.dirname(os.path.abspath(__file__))
    search_paths = []

    # ── --from-java mode: read raw .java files directly ──
    if args.from_java:
        java_dir = os.path.abspath(args.from_java)
        if not os.path.isdir(java_dir):
            print(f"错误: 目录不存在: {java_dir}")
            return
        print(f"模式: 从 Java 源文件目录导入 ({java_dir})")
        print(f"查找 .java 文件...")
        all_classes = parse_java_source_dir(java_dir)
        if not all_classes:
            print(f"错误: 未在 {java_dir} 中找到 .java 文件")
            return
        pkg_groups = {}
        for cls in all_classes:
            pkg = cls['package'] or 'default'
            pkg_groups.setdefault(pkg, []).append(cls)
        print(f"找到 {len(all_classes)} 个类, 分布在 {len(pkg_groups)} 个包中")
        for pkg, classes in sorted(pkg_groups.items()):
            m_count = sum(1 for c in classes for m in c['methods'])
            b_count = sum(1 for c in classes for m in c['methods'] if m.get('body'))
            print(f"  {pkg}: {len(classes)} 类, {m_count} 方法, {b_count} 含实现体")
        output_path = args.output
        if not os.path.isabs(output_path):
            output_path = os.path.join(script_dir, output_path)
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        create_database(output_path, all_classes, with_bodies=True)
        print(f"完成! 数据库保存到 {output_path}")
        return

    # ── Normal mode: read .txt files ──
    if args.source_dir:
        search_paths.append(os.path.abspath(args.source_dir))
    else:
        search_paths.append(args.data_dir)
        search_paths.append(os.path.join(script_dir, args.data_dir))
        search_paths.append(os.path.join(os.path.dirname(script_dir), args.data_dir))
        project_root = os.path.dirname(os.path.dirname(script_dir))
        search_paths.append(os.path.join(project_root, args.data_dir))

    files = []
    for path in search_paths:
        if os.path.isdir(path):
            files = glob.glob(os.path.join(path, '*.txt'))
            if files:
                break
        elif os.path.isfile(path) and path.endswith('.txt'):
            files = [path]
            break

    if not files:
        print(f"错误: 未找到 txt 文件。搜索路径: {search_paths}")
        return

    files.sort()
    print(f"找到 {len(files)} 个 API 包文件")
    if args.with_bodies:
        print("模式: 带方法体（CFR 反编译）")
    else:
        print("模式: 仅签名（传统 Javadoc/javap）")

    all_classes = []
    for fpath in files:
        pkg_name = os.path.splitext(os.path.basename(fpath))[0]
        size = os.path.getsize(fpath)
        print(f"  解析 {pkg_name} ({size:,} bytes) ...")
        classes = parse_file(fpath)
        for cls in classes:
            cls['source_file'] = f"{pkg_name}.txt"
        all_classes.extend(classes)
        methods_with_body = sum(1 for c in classes for m in c['methods'] if m.get('body'))
        print(f"    -> {len(classes)} 个类, {methods_with_body} 个方法含实现体")

    output_path = args.output
    if not os.path.isabs(output_path):
        output_path = os.path.join(script_dir, output_path)
    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    create_database(output_path, all_classes, with_bodies=args.with_bodies)
    print(f"完成! 数据库保存到 {output_path}")


if __name__ == '__main__':
    main()
