#!/usr/bin/env bash
set -euo pipefail

# ============================================================
#  Windchill 技能安装脚本 (Mac / Linux)
#  用法:
#     cd windchill-mac-pkg
#     bash install.sh
# ============================================================

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo ""
echo "╔══════════════════════════════════════════════════╗"
echo "║     Windchill 技能部署安装向导                   ║"
echo "╚══════════════════════════════════════════════════╝"
echo ""

# ── 确认 Python 版本 ──
if command -v python3 &>/dev/null; then
    PYTHON="python3"
    echo "✅ Python: $(python3 --version)"
elif command -v python &>/dev/null; then
    PYTHON="python"
    echo "✅ Python: $(python --version)"
else
    echo "❌ 错误: 未找到 Python3。请先安装: brew install python3"
    exit 1
fi

# ── 确认 pip ──
PIP=""
if command -v pip3 &>/dev/null; then PIP="pip3"
elif command -v pip &>/dev/null; then PIP="pip"
fi
if [ -z "$PIP" ]; then
    echo "❌ 错误: 未找到 pip。请先安装: python3 -m ensurepip"
    exit 1
fi
echo "✅ ${PIP} 已就绪"

# ── 询问安装目录 ──
DEFAULT_TARGET="${HOME}/workspace/windchill-tools"
read -p "📂 安装目录 [${DEFAULT_TARGET}]: " TARGET_DIR
TARGET_DIR="${TARGET_DIR:-${DEFAULT_TARGET}}"
TARGET_DIR="${TARGET_DIR/#\~/${HOME}}"
echo ""

SKILLS_DIR="${TARGET_DIR}/.claude/skills"
MCP_DIR="${TARGET_DIR}/mcp-windchill-server"
API_PKG_DIR="${TARGET_DIR}/windchill_api_packages"
DOC_DIR="${TARGET_DIR}/doc"

# ── 检查目标目录是否已存在 ──
if [ -d "${TARGET_DIR}" ]; then
    read -p "⚠️  目录已存在，是否覆盖? [y/N]: " OVERWRITE
    if [[ ! "${OVERWRITE}" =~ ^[Yy] ]]; then
        echo "已取消。"
        exit 1
    fi
fi

# ── 创建目录 ──
echo "📁 [1/5] 创建目录结构 ..."
mkdir -p "${SKILLS_DIR}"
mkdir -p "${MCP_DIR}/data"
mkdir -p "${MCP_DIR}/windchill_mcp"
mkdir -p "${API_PKG_DIR}"
mkdir -p "${DOC_DIR}"
mkdir -p "${TARGET_DIR}/.claude"
echo "  ✅ 目录已创建"

# ── 复制技能文件 ──
echo "📘 [2/5] 安装技能文件 (Skills) ..."
SKILL_COUNT=0
for skill in wc-codebase wc-mvc wc-lifecycle wc-query wc-crud wc-action; do
    if [ -f "${SCRIPT_DIR}/skills/${skill}.md" ]; then
        cp "${SCRIPT_DIR}/skills/${skill}.md" "${SKILLS_DIR}/"
        SKILL_COUNT=$((SKILL_COUNT + 1))
    fi
done
echo "  ✅ ${SKILL_COUNT} 个技能文件已安装"

# ── 复制 MCP 服务 ──
echo "🤖 [3/5] 安装 MCP Knowledge Server ..."
# 服务端脚本
cp "${SCRIPT_DIR}/mcp-server/"*.py "${MCP_DIR}/" 2>/dev/null || true
cp "${SCRIPT_DIR}/mcp-server/requirements.txt" "${MCP_DIR}/" 2>/dev/null || true
cp "${SCRIPT_DIR}/mcp-server/pyproject.toml" "${MCP_DIR}/" 2>/dev/null || true
cp "${SCRIPT_DIR}/mcp-server/"*.sql "${MCP_DIR}/" 2>/dev/null || true
# Python 包
cp "${SCRIPT_DIR}/mcp-server/windchill_mcp/"*.py "${MCP_DIR}/windchill_mcp/" 2>/dev/null || true
# 数据库文件
DB_COUNT=0
for db in "${SCRIPT_DIR}/mcp-server/data/"*.db; do
    if [ -f "$db" ]; then
        cp "$db" "${MCP_DIR}/data/"
        DB_COUNT=$((DB_COUNT + 1))
    fi
done
echo "  ✅ MCP 服务已安装 (${DB_COUNT} 个数据库文件)"

# ── 复制 API 包源文件 ──
echo "📄 [4/5] 安装 API 包源文件 ..."
API_COUNT=0
for f in "${SCRIPT_DIR}/api_packages/"*.txt; do
    if [ -f "$f" ]; then
        cp "$f" "${API_PKG_DIR}/"
        API_COUNT=$((API_COUNT + 1))
    fi
done
echo "  ✅ ${API_COUNT} 个 API 包文件"

# ── 复制文档 ──
for f in "${SCRIPT_DIR}/doc/"*.md; do
    [ -f "$f" ] && cp "$f" "${DOC_DIR}/" 2>/dev/null || true
done

# ── 配置 Claude Code ──
echo "⚙️  [5/5] 配置 Claude Code ..."

cat > "${TARGET_DIR}/.claude/settings.local.json" <<- 'LOCALEOF'
{
  "permissions": {
    "allow": [
      "Bash(*)",
      "mcp__plugin_claude-mem_mcp-search__smart_search",
      "mcp__plugin_claude-mem_mcp-search__search",
      "mcp__sequential-thinking__sequentialthinking",
      "mcp__filesystem__create_directory",
      "mcp__context7__resolve-library-id",
      "mcp__filesystem__read_text_file"
    ],
    "ask": [
      "Bash(rm *)",
      "Bash(rmdir *)",
      "Bash(git reset --hard *)",
      "Bash(git push --force *)",
      "Bash(git branch -D *)",
      "Bash(git clean -fd *)"
    ]
  }
}
LOCALEOF

cat > "${TARGET_DIR}/.claude/settings.json" <<- JSONEOF
{
  "mcpServers": {
    "windchill-knowledge": {
      "command": "${PYTHON}",
      "args": ["${MCP_DIR}/server.py"],
      "env": {
        "WINDCHILL_API_DB": "${MCP_DIR}/data/windchill_api.db",
        "WINDCHILL_CODEBASE_DB": "${MCP_DIR}/data/codebase_index.db",
        "WINDCHILL_SCHEMA_DB": "${MCP_DIR}/data/windchill_schema.db"
      }
    }
  }
}
JSONEOF

echo "  ✅ 配置文件已生成"

# ── 复制技能到 Claude Code 全局目录 ──
GLOBAL_SKILLS="${HOME}/.claude/skills"
if [ -d "${GLOBAL_SKILLS}" ]; then
    cp "${SKILLS_DIR}"/*.md "${GLOBAL_SKILLS}/" 2>/dev/null || true
    echo "  ✅ 技能已同步到全局目录: ${GLOBAL_SKILLS}"
fi

# ── 安装 Python 依赖 ──
echo ""
echo "--------------------------------------------------"
echo "  安装 Python 依赖"
echo "--------------------------------------------------"
${PIP} install -r "${MCP_DIR}/requirements.txt" 2>/dev/null && \
    echo "  ✅ MCP 依赖安装成功" || \
    echo "  ⚠️  pip 安装失败，请手动执行: ${PIP} install mcp>=1.0.0"

(cd "${MCP_DIR}" && ${PIP} install -e . 2>/dev/null) && echo "  ✅ 以包模式安装成功" || true

# ── 验证 ──
echo ""
echo "--------------------------------------------------"
echo "  验证安装"
echo "--------------------------------------------------"
echo "  MCP 服务路径: ${MCP_DIR}/server.py"
echo "  API 索引:     ${MCP_DIR}/data/windchill_api.db"
echo ""
if [ -f "${MCP_DIR}/data/windchill_api.db" ]; then
    SIZE=$(du -h "${MCP_DIR}/data/windchill_api.db" | cut -f1)
    echo "  ✅ API 数据库 (${SIZE})"
else
    echo "  ⚠️  API 数据库不存在，需要重建索引"
fi

# ── 完成 ──
echo ""
echo "╔══════════════════════════════════════════════════╗"
echo "║          🎉  安装完成!                          ║"
echo "╚══════════════════════════════════════════════════╝"
echo ""
echo "  安装目录: ${TARGET_DIR}"
echo ""
echo "  在 Claude Code 中使用:"
echo "    cd ${TARGET_DIR}"
echo "    (然后正常使用 Windchill 技能)"
echo ""
echo "  测试 MCP 服务:"
echo "    cd ${MCP_DIR} && ${PYTHON} server.py"
echo ""
echo "  更多帮助: cat ${SCRIPT_DIR}/README.md"
echo ""

# ── 摘要 ──
echo "┌─────────────────────────────────────────────────┐"
echo "│                迁移内容摘要                      │"
echo "├─────────────────────────────────────────────────┤"
printf "│  技能文件 (Skills):   %2d 个                    │\n" ${SKILL_COUNT}
printf "│  API 包源文件:       %2d 个                    │\n" ${API_COUNT}
printf "│  数据库文件:         %2d 个                    │\n" ${DB_COUNT}
echo "│  MCP 工具:            13 个                    │"
echo "└─────────────────────────────────────────────────┘"
echo ""
