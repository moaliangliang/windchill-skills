"""
decompile_packages.py — 使用 CFR 反编译 Windchill 核心包，提取含方法体的源码。

在公司的 Windchill 开发服务器上运行，将带方法体的源码输出到指定目录。
然后复制回本机，用 build_index.py --with-bodies 导入知识库。

用法:
  # 扫描 WT_HOME 目录自动查找 JAR，反编译指定包
  python decompile_packages.py \\
      --wt-home /ptc/Windchill_11.0/Windchill \\
      --packages wt.bom,wt.lifecycle,wt.workflow,wt.change2 \\
      --output ./decompiled

  # 或直接指定 JAR
  python decompile_packages.py \\
      --jar /ptc/Windchill_11.0/Windchill/codebase/WEB-INF/lib/wt.jar \\
      --include "wt\\.bom\\..*" \\
      --output ./decompiled

输出:
  ./decompiled/
    wt.bom.txt        # build_index.py 可直接导入的格式
    wt.lifecycle.txt
    ...
"""

import argparse
import os
import re
import subprocess
import sys
import glob
import shutil
import tempfile
from pathlib import Path


# ── Configuration ────────────────────────────────────────────────

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_CFR_JAR = os.path.expanduser("~/tools/cfr.jar")


# ── Utils ────────────────────────────────────────────────────────

def find_cfr_jar() -> str:
    """Locate CFR JAR, searching common paths."""
    candidates = [
        os.environ.get("CFR_JAR"),
        DEFAULT_CFR_JAR,
        "/usr/local/lib/cfr.jar",
        "/opt/homebrew/lib/cfr.jar",
        "/usr/share/java/cfr.jar",
    ]
    for path in candidates:
        if path and os.path.isfile(path):
            return path
    # Try to find it
    for root in [os.path.expanduser("~"), "/opt", "/usr/local"]:
        for found in glob.glob(os.path.join(root, "**", "cfr*.jar"), recursive=True):
            return found
    raise FileNotFoundError(
        "未找到 CFR JAR。请下载: curl -Lo ~/tools/cfr.jar "
        "https://www.benf.org/other/cfr/cfr-0.152.jar"
    )


def find_jar_for_package(wt_home: str, package: str) -> list[str]:
    """在 WT_HOME 中找出包含指定包的 JAR 文件。

    返回匹配的 JAR 路径列表（按文件大小排序，优先选择最小的）。
    """
    lib_dirs = [
        os.path.join(wt_home, "codebase", "WEB-INF", "lib"),
        os.path.join(wt_home, "lib"),
    ]
    pkg_path = package.replace(".", "/")
    matching = []

    for lib_dir in lib_dirs:
        if not os.path.isdir(lib_dir):
            continue
        jars = glob.glob(os.path.join(lib_dir, "*.jar"))
        for jar_path in jars:
            try:
                result = subprocess.run(
                    ["jar", "tf", jar_path],
                    capture_output=True, text=True, timeout=60,
                )
                if pkg_path in result.stdout:
                    matching.append(jar_path)
            except (subprocess.TimeoutExpired, OSError) as e:
                print(f"  [警告] 无法扫描 {jar_path}: {e}")

    # Prefer smaller JARs (more specific)
    matching.sort(key=lambda p: os.path.getsize(p))
    return matching


def decompile_with_cfr(
    jar_path: str,
    output_dir: str,
    include_pattern: str = "",
    extra_classpath: list[str] = None,
    cfr_jar: str = "",
) -> None:
    """使用 CFR 反编译 JAR 中的指定包到输出目录。

    使用 CFR 的 --includeonly 过滤包。
    """
    if not cfr_jar:
        cfr_jar = find_cfr_jar()

    cmd = [
        "java", "-jar", cfr_jar,
        jar_path,
        "--outputdir", output_dir,
        "--silent", "true",
        "--comments", "false",
        "--caseinsensitivefs", "false",
        "--hideutf", "true",
        "--stringbuffer", "false",
        "--forloop", "false",
        "--finally", "false",
        "--commenter", "false",
    ]

    if include_pattern:
        cmd.extend(["--includeonly", include_pattern])

    if extra_classpath:
        cp = ":".join(extra_classpath)
        cmd.extend(["--extraclasspath", cp])

    print(f"  Running: java -jar cfr.jar ... {os.path.basename(jar_path)}")
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
    if result.returncode != 0:
        print(f"  [CFR 警告] 返回码 {result.returncode}")
        if result.stderr:
            # Print last few lines
            stderr_lines = result.stderr.strip().split("\n")
            for line in stderr_lines[-5:]:
                print(f"    {line}")


def parse_decompiled_sources(src_dir: str, package: str) -> str:
    """将 CFR 反编译的源文件解析为 build_index.py 兼容格式。

    输出的格式与现有 windchill_api_packages/*.txt 一致，
    但额外包含了方法体（在方法签名后的 { } 中）。
    """
    output_lines = []
    output_lines.append(f"// ================================================================")
    output_lines.append(f"// 包: {package}")
    output_lines.append(f"// 来源: {src_dir}")
    output_lines.append(f"// ================================================================")
    output_lines.append("")

    # Walk the output directory for Java files
    java_files = glob.glob(os.path.join(src_dir, "**", "*.java"), recursive=True)
    java_files.sort()

    class_count = 0
    for java_file in java_files:
        rel_path = os.path.relpath(java_file, src_dir)
        # Normalize path separators
        rel_path = rel_path.replace(os.sep, "/")

        with open(java_file, "r", encoding="utf-8", errors="replace") as f:
            source = f.read()

        # Parse top-level classes from the source
        # Each file may have multiple classes
        classes = extract_classes(source, rel_path)
        for cls_text in classes:
            output_lines.append(cls_text)
            output_lines.append("")
            class_count += 1

    # Update header with actual class count
    if class_count > 0:
        output_lines[1] = f"// 包: {package} (反编译: {class_count} 类)"

    return "\n".join(output_lines)


def extract_classes(source: str, source_file: str) -> list[str]:
    """从反编译的 Java 源文件中提取每个类的完整文本（含方法体）。"""
    # Remove package and import lines
    body = re.sub(r'^package\s+[^;]+;\s*', '', source, count=1, flags=re.MULTILINE)
    body = re.sub(r'^import\s+[^;]+;\s*', '', body, flags=re.MULTILINE)

    # Split the remaining content into class-level blocks
    # A class block starts with a class/interface/enum declaration
    # at the top nesting level (not inside another class)

    classes = []
    # Track brace depth to find top-level class boundaries
    i = 0
    while i < len(body):
        # Skip whitespace and comments
        c = body[i]
        if c in ' \t\n\r':
            i += 1
            continue

        # Check for class/interface/enum declaration at top level
        # Look for regex patterns like: [modifiers] class Name ...
        match = re.match(
            r'(?:\w+\s+)*(?:class|interface|enum|@interface)\s+\w+',
            body[i:],
        )
        if not match:
            # Skip to next line
            nl = body.find('\n', i)
            if nl < 0:
                break
            i = nl + 1
            continue

        # Found a class declaration - find its brace block
        start = i
        # Find the opening brace
        brace_pos = body.find('{', i)
        if brace_pos < 0:
            break

        # Walk braces to find the matching closing brace
        depth = 0
        pos = brace_pos
        while pos < len(body):
            if body[pos] == '{':
                depth += 1
            elif body[pos] == '}':
                depth -= 1
                if depth == 0:
                    # End of class
                    end = pos + 1
                    class_text = body[start:end].strip()
                    if class_text:
                        classes.append(
                            f"// Compiled from \"{source_file}\"\n"
                            f"{class_text}\n"
                        )
                    i = end
                    break
            pos += 1
        else:
            # Unmatched brace - skip this declaration
            i = brace_pos + 1

    return classes


def consolidate_output(output_dir: str, final_dir: str) -> dict[str, str]:
    """将反编译输出按包合并为每个包一个文件。"""
    os.makedirs(final_dir, exist_ok=True)
    result_files = {}

    # Group Java files by package
    pkg_files = {}
    for java_file in glob.glob(os.path.join(output_dir, "**", "*.java"), recursive=True):
        rel_path = os.path.relpath(java_file, output_dir)
        # Convert filesystem path to package name
        pkg = os.path.dirname(rel_path).replace(os.sep, ".")
        if not pkg:
            # Default package - use file-based naming
            continue
        pkg_files.setdefault(pkg, []).append(java_file)

    # If no package grouping found (CFR flat output), try to infer from source
    if not pkg_files:
        # Files are directly in output_dir; check their package declarations
        for java_file in glob.glob(os.path.join(output_dir, "*.java"), recursive=False):
            with open(java_file, "r", encoding="utf-8") as f:
                source = f.read()
            pkg_match = re.search(r'^package\s+([^;]+);', source, re.MULTILINE)
            if pkg_match:
                pkg = pkg_match.group(1).strip()
                pkg_files.setdefault(pkg, []).append(java_file)

    if not pkg_files:
        print("  [警告] 无法识别包结构，将输出放在一个文件中")
        all_source = ""
        for java_file in sorted(glob.glob(os.path.join(output_dir, "**", "*.java"), recursive=True)):
            rel_path = os.path.relpath(java_file, output_dir)
            with open(java_file, "r", encoding="utf-8") as f:
                source = f.read()
            classes = extract_classes(source, rel_path.replace(os.sep, "/"))
            for cls_text in classes:
                all_source += cls_text + "\n"
        out_path = os.path.join(final_dir, "decompiled.txt")
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(f"// 包: merged (反编译)\n// 来源: {output_dir}\n//\n{all_source}")
        result_files["merged"] = out_path
        return result_files

    for pkg, files in sorted(pkg_files.items()):
        all_source = ""
        class_count = 0
        for java_file in sorted(files):
            rel_path = os.path.relpath(java_file, output_dir)
            with open(java_file, "r", encoding="utf-8") as f:
                source = f.read()
            classes = extract_classes(source, rel_path.replace(os.sep, "/"))
            for cls_text in classes:
                all_source += cls_text + "\n"
                class_count += 1

        out_path = os.path.join(final_dir, f"{pkg}.txt")
        header = (
            f"// ================================================================\n"
            f"// 包: {pkg} (反编译: {class_count} 类)\n"
            f"// ================================================================\n\n"
        )
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(header + all_source)
        result_files[pkg] = out_path
        print(f"  -> {pkg}: {class_count} 类 -> {out_path}")

    return result_files


# ── Main ─────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="反编译 Windchill 包，提取带方法体的源码"
    )
    parser.add_argument(
        "--wt-home",
        help="Windchill 安装目录 (如 /ptc/Windchill_11.0/Windchill)",
    )
    parser.add_argument(
        "--jar",
        help="直接指定 JAR 文件路径",
    )
    parser.add_argument(
        "--packages",
        required=True,
        help="要反编译的包名，逗号分隔 (如 wt.bom,wt.lifecycle,wt.workflow)",
    )
    parser.add_argument(
        "--include",
        help="CFR includeonly 正则 (如 wt\\.bom\\..*)，与 --jar 联用",
    )
    parser.add_argument(
        "--output",
        default="./decompiled",
        help="最终输出目录 (默认 ./decompiled)",
    )
    parser.add_argument(
        "--cfr-jar",
        default="",
        help="CFR JAR 路径 (默认自动查找)",
    )
    args = parser.parse_args()

    # Resolve CFR
    try:
        cfr_jar = args.cfr_jar or find_cfr_jar()
        print(f"CFR: {cfr_jar}")
    except FileNotFoundError as e:
        print(f"错误: {e}")
        sys.exit(1)

    packages = [p.strip() for p in args.packages.split(",")]
    final_dir = os.path.abspath(args.output)
    tmp_dir = tempfile.mkdtemp(prefix="cfr_output_")

    try:
        if args.jar:
            # ── 直接反编译指定 JAR ──
            jar_path = os.path.abspath(args.jar)
            if not os.path.isfile(jar_path):
                print(f"错误: JAR 文件不存在: {jar_path}")
                sys.exit(1)

            include = args.include or "|".join(
                re.escape(p) + "\\..*" for p in packages
            )
            print(f"\n反编译 JAR: {jar_path}")
            print(f"  包含模式: {include}")

            decompile_with_cfr(
                jar_path, tmp_dir, include,
                cfr_jar=cfr_jar,
            )

            files = consolidate_output(tmp_dir, final_dir)
            print(f"\n完成! 共生成了 {len(files)} 个文件:")
            for pkg, path in sorted(files.items()):
                size = os.path.getsize(path)
                print(f"  {pkg}: {path} ({size:,} bytes)")

        elif args.wt_home:
            # ── 扫描 WT_HOME 自动查找 JAR ──
            wt_home = os.path.abspath(args.wt_home)
            if not os.path.isdir(wt_home):
                print(f"错误: WT_HOME 不存在: {wt_home}")
                sys.exit(1)

            lib_dir = os.path.join(wt_home, "codebase", "WEB-INF", "lib")
            if not os.path.isdir(lib_dir):
                print(f"错误: lib 目录不存在: {lib_dir}")
                sys.exit(1)

            print(f"WT_HOME: {wt_home}")
            print(f"包列表: {', '.join(packages)}")
            print()

            # Add common dependent JARs to classpath
            extra_jars = glob.glob(os.path.join(lib_dir, "*.jar"))

            for pkg in packages:
                print(f"\n{'='*60}")
                print(f"处理包: {pkg}")
                print(f"{'='*60}")

                jars = find_jar_for_package(wt_home, pkg)
                if not jars:
                    print(f"  [错误] 未找到包含 {pkg} 的 JAR")
                    continue

                print(f"  找到 {len(jars)} 个候选 JAR")
                jar = jars[0]  # Use the smallest matching JAR
                print(f"  使用: {jar} ({os.path.getsize(jar):,} bytes)")

                include = re.escape(pkg) + "\\..*"
                pkg_tmp = os.path.join(tmp_dir, pkg)
                os.makedirs(pkg_tmp, exist_ok=True)

                decompile_with_cfr(
                    jar, pkg_tmp, include,
                    extra_classpath=extra_jars,
                    cfr_jar=cfr_jar,
                )

            files = consolidate_output(tmp_dir, final_dir)
            print(f"\n{'='*60}")
            print(f"全部完成! 输出目录: {final_dir}")
            print(f"共生成了 {len(files)} 个包文件:")
            for pkg, path in sorted(files.items()):
                size = os.path.getsize(path)
                print(f"  {pkg}: {path} ({size:,} bytes)")

            print(f"\n下一步:")
            print(f"  将这些文件复制到本机后，运行:")
            print(f"  python build_index.py --source-dir {final_dir} --with-bodies")

        else:
            print("错误: 请指定 --wt-home 或 --jar")
            sys.exit(1)

    finally:
        # Cleanup temp directory
        if os.path.isdir(tmp_dir):
            shutil.rmtree(tmp_dir)


if __name__ == "__main__":
    main()
