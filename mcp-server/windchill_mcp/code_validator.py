"""
code_validator.py — Validate Windchill Java code against the API knowledge base.

Scans Java source code for Windchill API references and validates them:
  1. Import statements -> check class exists
  2. Extends/implements -> check class/interface exists
  3. Method calls on Windchill objects -> check method exists (by name heuristics)
  4. Known type references -> validate against imports

Usage:
    from code_validator import validate_java_code
    report = validate_java_code(source_code, knowledge_base)
"""

import re
import json


# -- Regex patterns ----------------------------------------------------------

RE_IMPORT = re.compile(r'^\s*import\s+([\w.*]+)\s*;', re.MULTILINE)
RE_CLASS_DECL = re.compile(
    r'(?:public\s+)?(?:abstract\s+|final\s+)?(?:class|interface|enum)\s+(\w+)'
    r'(?:\s+extends\s+([\w.]+))?'
    r'(?:\s+implements\s+([\w.,\s]+))?'
)
RE_EXTENDS = re.compile(r'extends\s+([\w.]+)')
RE_IMPLEMENTS = re.compile(r'implements\s+([\w.,\s]+)')
RE_METHOD_CALL = re.compile(r'(\w+(?:\.\w+)*)\s*\.\s*(\w+)\s*\(')
RE_NEW_OBJECT = re.compile(r'new\s+(\w+(?:\.\w+)*)\s*\(')
RE_ANNOTATION = re.compile(r'@(\w+)')

# Windchill / GWC package prefixes
WINDCHILL_PACKAGES = ('wt.', 'com.ptc.', 'com.ptc.windchill.', 'ext.gwc.')


def extract_windchill_imports(source: str) -> list[str]:
    """Extract all import statements that reference Windchill packages."""
    imports = RE_IMPORT.findall(source)
    return [i for i in imports if i.startswith(WINDCHILL_PACKAGES)]


def _get_simple_name(full_name: str) -> str:
    return full_name.split('.')[-1]


def _get_package(full_name: str) -> str:
    last_dot = full_name.rfind('.')
    return full_name[:last_dot] if last_dot >= 0 else ''


def _find_line(source: str, target: str, offset: int = 0) -> int:
    """Find the 1-based line number of a target substring in source."""
    idx = source.find(target, offset)
    if idx < 0:
        return -1
    return source[:idx].count('\n') + 1


def _find_line_re(source: str, pattern: re.Pattern, after: int = 0) -> int:
    """Find the 1-based line number matching a regex pattern."""
    m = pattern.search(source[after:])
    if not m:
        return -1
    return source[:after + m.start()].count('\n') + 1


_INDEXED_PACKAGES: set | None = None


def _get_indexed_packages(kb) -> set[str]:
    global _INDEXED_PACKAGES
    if _INDEXED_PACKAGES is not None:
        return _INDEXED_PACKAGES
    try:
        import sqlite3
        conn = sqlite3.connect(kb.db_path)
        cursor = conn.cursor()
        rows = cursor.execute("SELECT DISTINCT package FROM classes").fetchall()
        conn.close()
        _INDEXED_PACKAGES = set(r[0] for r in rows)
    except Exception:
        _INDEXED_PACKAGES = set()
    return _INDEXED_PACKAGES


def _package_is_indexed(package: str, kb) -> bool:
    if not package:
        return False
    indexed = _get_indexed_packages(kb)
    parts = package.split('.')
    for i in range(len(parts), 0, -1):
        candidate = '.'.join(parts[:i])
        if candidate in indexed:
            return True
    return False


def validate_java_code(source: str, kb) -> str:
    """Validate Java source code against Windchill API knowledge base.

    Args:
        source: Java source code as string
        kb: KnowledgeBase instance for API lookups

    Returns:
        JSON string with validation report (each issue has a 'line' field)
    """
    results = {
        "summary": {"passed": 0, "warnings": 0, "errors": 0},
        "imports": [],
        "hierarchy": [],
        "methods": [],
        "annotations": [],
        "recommendations": [],
    }

    windchill_imports = extract_windchill_imports(source)
    seen_classes = {}

    # -- 1. Validate imports ------------------------------------------------
    for imp in windchill_imports:
        line = _find_line(source, imp)
        if imp.endswith('.*'):
            results["imports"].append({
                "import": imp, "line": line,
                "status": "info",
                "message": "通配符导入，跳过逐类验证",
            })
            continue

        check = json.loads(kb.lookup_class(imp))
        if "error" in check:
            pkg = _get_package(imp)
            if pkg and not _package_is_indexed(pkg, kb):
                entry = {
                    "import": imp, "line": line,
                    "status": "warning",
                    "message": f"包 '{pkg}' 未在知识库中索引（该 API 可能真实存在，建议补充索引）",
                }
                results["imports"].append(entry)
                results["summary"]["warnings"] += 1
                seen_classes[_get_simple_name(imp)] = imp
            else:
                suggestions = check.get("suggestions", [])
                if suggestions:
                    entry = {
                        "import": imp, "line": line,
                        "status": "warning",
                        "message": f"类 '{imp}' 未精确匹配，建议: {suggestions[0]}",
                        "suggestions": suggestions,
                    }
                    results["imports"].append(entry)
                    results["summary"]["warnings"] += 1
                    seen_classes[_get_simple_name(imp)] = suggestions[0]
                else:
                    entry = {
                        "import": imp, "line": line,
                        "status": "error",
                        "message": f"类 '{imp}' 在知识库中不存在（可能是幻觉，请核实）",
                    }
                    results["imports"].append(entry)
                    results["summary"]["errors"] += 1
        else:
            entry = {
                "import": imp, "line": line,
                "status": "passed",
                "class": check.get("class", imp),
                "kind": check.get("kind", "class"),
            }
            results["imports"].append(entry)
            results["summary"]["passed"] += 1
            seen_classes[_get_simple_name(imp)] = imp

    # -- 2. Validate hierarchy (extends/implements) --------------------------
    ext_match = RE_EXTENDS.search(source)
    if ext_match:
        parent_class = ext_match.group(1)
        line = _find_line_re(source, RE_EXTENDS)
        if parent_class in seen_classes or parent_class.startswith(WINDCHILL_PACKAGES):
            full_name = seen_classes.get(parent_class, parent_class)
            check = json.loads(kb.lookup_class(full_name))
            if "error" in check:
                pkg = _get_package(full_name)
                if pkg and not _package_is_indexed(pkg, kb):
                    results["hierarchy"].append({
                        "type": "extends", "class": parent_class, "line": line,
                        "status": "warning",
                        "message": f"父类 '{parent_class}' 在未索引的包中，请核实",
                    })
                    results["summary"]["warnings"] += 1
                else:
                    results["hierarchy"].append({
                        "type": "extends", "class": parent_class, "line": line,
                        "status": "error",
                        "message": f"父类 '{parent_class}' 不存在（可能是幻觉）",
                    })
                    results["summary"]["errors"] += 1
            else:
                results["hierarchy"].append({
                    "type": "extends", "class": check.get("class", parent_class), "line": line,
                    "status": "passed",
                    "kind": check.get("kind", "class"),
                })
                results["summary"]["passed"] += 1

    impl_match = RE_IMPLEMENTS.search(source)
    if impl_match:
        interfaces = [i.strip() for i in impl_match.group(1).split(',')]
        impl_line = _find_line_re(source, RE_IMPLEMENTS)
        for iface in interfaces:
            if iface in seen_classes or iface.startswith(WINDCHILL_PACKAGES):
                full_name = seen_classes.get(iface, iface)
                check = json.loads(kb.lookup_class(full_name))
                if "error" in check:
                    pkg = _get_package(full_name)
                    if pkg and not _package_is_indexed(pkg, kb):
                        results["hierarchy"].append({
                            "type": "implements", "class": iface, "line": impl_line,
                            "status": "warning",
                            "message": f"接口 '{iface}' 在未索引的包中，请核实",
                        })
                        results["summary"]["warnings"] += 1
                    else:
                        results["hierarchy"].append({
                            "type": "implements", "class": iface, "line": impl_line,
                            "status": "error",
                            "message": f"接口 '{iface}' 不存在（可能是幻觉）",
                        })
                        results["summary"]["errors"] += 1
                else:
                    is_iface = check.get("is_interface", False)
                    results["hierarchy"].append({
                        "type": "implements", "class": check.get("class", iface), "line": impl_line,
                        "status": "passed" if is_iface else "warning",
                        "kind": check.get("kind", "interface"),
                        "message": "" if is_iface else f"'{iface}' 是 class 而非 interface，可能不符合 implements 语义",
                    })
                    if not is_iface:
                        results["summary"]["warnings"] += 1
                    else:
                        results["summary"]["passed"] += 1

    # -- 3. Validate annotation usage ---------------------------------------
    annotations = set(RE_ANNOTATION.findall(source))
    known_windchill_annotations = {
        'CustomEventListener', 'Event', 'WTEntry',
        'RemoteAccess', 'Persistable',
    }
    for ann in annotations:
        if ann in known_windchill_annotations:
            results["annotations"].append({
                "annotation": ann,
                "status": "info",
                "message": f"Windchill 注解 '{ann}' 已识别",
            })

    # -- 4. Validate method calls (heuristic) --------------------------------
    method_calls = RE_METHOD_CALL.findall(source)
    checked_methods = set()
    for obj_ref, method_name in method_calls:
        if obj_ref in seen_classes:
            key = f"{seen_classes[obj_ref]}.{method_name}"
            if key in checked_methods:
                continue
            checked_methods.add(key)

            check = kb.lookup_method(seen_classes[obj_ref], method_name)
            parsed = json.loads(check)
            if "error" in parsed:
                check2 = kb.lookup_method(obj_ref, method_name)
                parsed2 = json.loads(check2)
                if "error" in parsed2:
                    results["methods"].append({
                        "class": seen_classes[obj_ref],
                        "method": method_name,
                        "status": "warning",
                        "message": f"方法 '{obj_ref}.{method_name}()' 未在 API 中找到（可能是自定义方法或重名）",
                    })
                    results["summary"]["warnings"] += 1
                else:
                    results["methods"].append({
                        "class": seen_classes[obj_ref],
                        "method": method_name,
                        "status": "passed",
                        "overloads": len(parsed2.get("overloads", [])),
                    })
                    results["summary"]["passed"] += 1
            else:
                results["methods"].append({
                    "class": parsed.get("class", seen_classes[obj_ref]),
                    "method": method_name,
                    "status": "passed",
                    "overloads": len(parsed.get("overloads", [])),
                })
                results["summary"]["passed"] += 1

    # -- 5. Recommendations -------------------------------------------------
    if results["summary"]["errors"] > 0:
        results["recommendations"].append(
            f"发现 {results['summary']['errors']} 个错误，请修正后重新验证"
        )
    if results["summary"]["warnings"] > 0:
        results["recommendations"].append(
            f"发现 {results['summary']['warnings']} 个警告，建议检查"
        )
    if results["summary"]["passed"] > 0:
        results["recommendations"].append(
            f"{results['summary']['passed']} 项验证通过"
        )

    return json.dumps(results, ensure_ascii=False, indent=2)


def annotate_java_code(source: str, kb) -> str:
    """Validate and annotate Java source with GWC-REVIEW comments.

    Injects `// GWC-REVIEW: ...` comments next to lines that reference
    unverifiable APIs (errors or warnings from validation).

    Args:
        source: Java source code as string
        kb: KnowledgeBase instance

    Returns:
        Annotated Java source code with review markers.
    """
    parsed = json.loads(validate_java_code(source, kb))

    issues = []
    for entry in (parsed.get("imports", [])
                  + parsed.get("hierarchy", [])):
        if entry.get("status") in ("error", "warning"):
            issues.append(entry)

    if not issues:
        return source

    lines = source.split('\n')
    # Collect per-line comments (line number -> comment text), processing from
    # bottom up so line numbers stay valid.
    line_comments = {}
    for issue in issues:
        ln = issue.get("line")
        if ln is None or ln < 1 or ln > len(lines):
            continue
        tag = "GWC-REVIEW"
        msg = issue.get("message", "")
        if tag not in line_comments:
            line_comments[ln] = f"// {tag}: {msg}"
        else:
            # Append additional issue to same line
            line_comments[ln] += f" // {msg}"

    # Insert comments after the relevant line (bottom-up to preserve offsets)
    result = list(lines)
    for ln in sorted(line_comments.keys(), reverse=True):
        comment = line_comments[ln]
        # If line already has a GWC-REVIEW, replace; otherwise append after
        if result[ln - 1].strip().endswith("*/"):
            result.insert(ln, comment)
        else:
            result[ln - 1] = result[ln - 1] + "  " + comment

    return '\n'.join(result)


def validate_java_code_with_annotations(source: str, kb) -> str:
    """Full validation with annotated source and human-readable summary.

    Returns JSON with:
      - summary: pass/warn/error counts
      - annotated_source: source with // GWC-REVIEW markers
      - report: full validation report
    """
    report = json.loads(validate_java_code(source, kb))
    annotated = annotate_java_code(source, kb)

    result = {
        "summary": report["summary"],
        "annotated_source": annotated,
        "report": report,
    }
    return json.dumps(result, ensure_ascii=False, indent=2)


def validate_java_file(filepath: str, kb) -> str:
    with open(filepath, 'r', encoding='utf-8', errors='replace') as f:
        source = f.read()
    return validate_java_code(source, kb)
