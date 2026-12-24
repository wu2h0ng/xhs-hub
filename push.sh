#!/usr/bin/env bash
# 在解压目录执行：bash push.sh <你的仓库URL> <分支名，默认main>
set -e
REMOTE="${1:?用法: bash push.sh git@github.com:你/xhs-hub.git [branch]}"
BRANCH="${2:-main}"

cd "$(dirname "$0")"
git remote add origin "$REMOTE" 2>/dev/null || git remote set-url origin "$REMOTE"
git push -u origin "$BRANCH"

echo ""
echo "✅ 推送完成。运营侧安装："
echo "   git clone --recurse-submodules $REMOTE"
echo "   cd xhs-hub && pip install -e ."
