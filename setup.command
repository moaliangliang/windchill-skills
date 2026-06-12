#!/usr/bin/env bash
# Mac 双击可执行: 直接在终端中运行安装向导
# 使用方式: 在 Finder 中双击此文件
cd "$(dirname "${BASH_SOURCE[0]}")"
echo ""
echo "==============================================="
echo "  Windchill 技能安装向导"
echo "==============================================="
echo ""
bash install.sh
echo ""
echo "按 Enter 键退出..."
read -r
