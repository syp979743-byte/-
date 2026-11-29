#!/bin/bash
# ============================================================
#  플레이리스트 공장 (맥) - START HERE. 이것만 더블클릭.
#
#  이 컴퓨터가 준비됐는지 확인한다. 뭐가 없으면 설치를 한 번 돌리고,
#  이어서 클로드코드를 띄운다. 다 있으면 바로 띄운다.
#  그러니 처음이든 백 번째든 이 파일만 더블클릭하면 된다.
# ============================================================
set -uo pipefail
cd "$(dirname "$0")"
HERE="$(pwd)"

export PATH="/opt/homebrew/bin:/opt/homebrew/sbin:/usr/local/bin:$HOME/.local/bin:$PATH"

echo ""
echo " ============================================================"
echo "  Playlist Factory (Mac)"
echo " ============================================================"
echo "  folder : $HERE"
echo ""
echo "  Checking this Mac..."

NEEDSETUP=0
command -v claude  >/dev/null 2>&1 || NEEDSETUP=1
command -v python3 >/dev/null 2>&1 || NEEDSETUP=1
command -v ffmpeg  >/dev/null 2>&1 || NEEDSETUP=1
command -v ffprobe >/dev/null 2>&1 || NEEDSETUP=1
[ -d "$HERE/.venv" ] || NEEDSETUP=1
grep -q "sk-" "$HERE/keys.local.json" 2>/dev/null || NEEDSETUP=1

if [ "$NEEDSETUP" = "1" ]; then
  echo "  Something is missing - running the installer once."
  echo "  (already-installed items are skipped, so this is safe to repeat)"
  echo ""
  bash "$HERE/설치.sh"
  echo ""
  export PATH="/opt/homebrew/bin:/opt/homebrew/sbin:/usr/local/bin:$HOME/.local/bin:$PATH"
  hash -r
fi

if ! command -v claude >/dev/null 2>&1; then
  echo ""
  echo "  [!] claude command not found. Try opening a new Terminal window and run again."
  echo "      Or install by hand: npm install -g @anthropic-ai/claude-code"
  echo ""
  read -r -p "  Press Enter to close..." _
  exit 1
fi

echo "  Ready. Starting Claude Code."
echo "  If this is the first run it will ask you to sign in - just follow it."
echo ""
echo "  Then tell it (Korean is fine):"
echo "    1 hour playlist - make one episode"
echo ""

claude
