#!/bin/bash
# ============================================================
#  플레이리스트 공장 - 설치기 (맥 전용)
#  이미 깔려 있는 건 건너뛰니까 몇 번을 돌려도 안전하다.
# ============================================================
set -uo pipefail
cd "$(dirname "$0")"
HERE="$(pwd)"

export PATH="/opt/homebrew/bin:/opt/homebrew/sbin:/usr/local/bin:$HOME/.local/bin:$PATH"

echo ""
echo " ============================================================"
echo "  Playlist Factory - 설치"
echo " ============================================================"
echo ""

# 1) Homebrew
if ! command -v brew >/dev/null 2>&1; then
  echo "  [1/5] Homebrew 설치 중..."
  NONINTERACTIVE=1 /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
  if [ -x /opt/homebrew/bin/brew ]; then
    eval "$(/opt/homebrew/bin/brew shellenv)"
  elif [ -x /usr/local/bin/brew ]; then
    eval "$(/usr/local/bin/brew shellenv)"
  fi
else
  echo "  [1/5] Homebrew 이미 있음"
fi

# 2) python3 / ffmpeg (ffprobe 포함) / node (claude CLI용)
for pkg in python3 ffmpeg node; do
  if command -v "$pkg" >/dev/null 2>&1; then
    echo "  [2/5] $pkg 이미 있음"
  else
    echo "  [2/5] $pkg 설치 중..."
    brew install "$pkg"
  fi
done

# 3) Claude Code CLI
if command -v claude >/dev/null 2>&1; then
  echo "  [3/5] claude 이미 있음"
else
  echo "  [3/5] Claude Code 설치 중..."
  npm install -g @anthropic-ai/claude-code
fi

# 4) 파이썬 가상환경 + 패키지
if [ ! -d "$HERE/.venv" ]; then
  echo "  [4/5] 파이썬 가상환경 만드는 중..."
  python3 -m venv "$HERE/.venv"
else
  echo "  [4/5] 가상환경 이미 있음"
fi
"$HERE/.venv/bin/pip" install --quiet --upgrade pip
"$HERE/.venv/bin/pip" install --quiet -r "$HERE/requirements.txt"

# 5) API 키 (keys.local.json)
if [ ! -f "$HERE/keys.local.json" ]; then
  cp "$HERE/keys.local.json.example" "$HERE/keys.local.json"
fi

if ! grep -q '"evolink": *"sk-' "$HERE/keys.local.json" 2>/dev/null; then
  echo ""
  echo "  [5/5] evolink.ai API 키가 필요하다 (썸네일 이미지 생성용)."
  echo "        evolink.ai 로그인 -> 왼쪽 API Keys -> Create 에서 키를 받아라."
  read -r -p "        키를 여기에 붙여넣어라 (나중에 하려면 그냥 Enter): " EVOLINK_KEY
  if [ -n "$EVOLINK_KEY" ]; then
    "$HERE/.venv/bin/python" - "$HERE/keys.local.json" "$EVOLINK_KEY" <<'PYEOF'
import json, sys
path, key = sys.argv[1], sys.argv[2]
with open(path, encoding="utf-8") as f:
    data = json.load(f)
data["evolink"] = key
with open(path, "w", encoding="utf-8") as f:
    json.dump(data, f, ensure_ascii=False, indent=2)
PYEOF
    echo "        저장했다."
  else
    echo "        나중에 '$HERE/keys.local.json' 파일을 직접 열어서 evolink 값에 넣어도 된다."
  fi
else
  echo "  [5/5] API 키 이미 있음"
fi

echo ""
echo "  설치 완료."
echo ""
