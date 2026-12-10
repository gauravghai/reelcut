#!/usr/bin/env bash
# Reel Studio one-time setup. Safe to run again: it skips whatever is already done and ends with READY or NOT READY.
#   bash setup.sh            set up this folder (skills work when this folder is open in Claude)
#   bash setup.sh --global   also copy the skills to ~/.claude/skills so /edit-reel and /copy-edit work in any folder
#   bash setup.sh --force    re-unzip the two helper skills even if they're already there
set -u
cd "$(dirname "$0")"
WS="$PWD"
SK="$WS/.claude/skills"
KIT="$SK/edit-reel/kit/reelkit.py"
GLOBAL=0; FORCE=0
for a in "$@"; do [ "$a" = "--global" ] && GLOBAL=1; [ "$a" = "--force" ] && FORCE=1; done
say() { printf '%s\n' "$*"; }

say "== Reel Studio setup in $WS"

# ---------------------------------------------------------------- 1. command-line tools
if [ "$(uname)" = "Darwin" ]; then
  if ! command -v brew >/dev/null 2>&1; then
    for b in /opt/homebrew/bin/brew /usr/local/bin/brew; do [ -x "$b" ] && eval "$("$b" shellenv)"; done
  fi
  if ! command -v brew >/dev/null 2>&1; then
    say "NEED_BREW: Homebrew is missing. Paste this in the Terminal app (it asks for your Mac password), then run setup again:"
    say '  /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"'
    exit 1
  fi
  NEED=""
  command -v ffmpeg >/dev/null 2>&1 || NEED="$NEED ffmpeg"
  command -v node >/dev/null 2>&1 || NEED="$NEED node"
  command -v whisper-cli >/dev/null 2>&1 || NEED="$NEED whisper-cpp"
  command -v yt-dlp >/dev/null 2>&1 || NEED="$NEED yt-dlp"
  if [ -n "$NEED" ]; then say "-- installing:$NEED (a few minutes)"; brew install $NEED || { say "brew install failed"; exit 1; }; fi
else
  for t in ffmpeg node whisper-cli; do
    command -v $t >/dev/null 2>&1 || say "NEED_TOOL: install $t (Linux: apt/dnf; whisper-cli comes from whisper.cpp)"
  done
fi
NODE_MAJOR=$(node -p 'process.versions.node.split(".")[0]' 2>/dev/null || echo 0)
[ "$NODE_MAJOR" -ge 22 ] 2>/dev/null || say "NEED_NODE22: Node $NODE_MAJOR found, 22+ needed (brew upgrade node)"

# ---------------------------------------------------------------- 2. whisper model (word timings for captions)
M="$HOME/.cache/whisper/ggml-base.en.bin"
if [ ! -s "$M" ]; then
  say "-- downloading the whisper model (~140 MB, once)"
  mkdir -p "$(dirname "$M")"
  curl -fL --progress-bar -o "$M.part" "https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-base.en.bin" && mv "$M.part" "$M"
fi

# ---------------------------------------------------------------- 3. the two helper skills from their zips
find_zip() {  # $1 = name pattern; looks next to this script first, then in Downloads
  for d in "$WS" "$WS/.." "$HOME/Downloads"; do
    f=$(ls -t "$d"/$1 2>/dev/null | head -1); [ -n "$f" ] && { echo "$f"; return; }
  done
}
unpack() {  # $1 = zip pattern, $2 = skill name, $3 = path of the skill inside the zip (relative to its top folder)
  local dest="$SK/$2"
  if [ -f "$dest/SKILL.md" ] && [ $FORCE = 0 ]; then say "OK  $2 skill already installed"; return; fi
  local z; z=$(find_zip "$1")
  if [ -z "$z" ]; then
    if [ -f "$HOME/.claude/skills/$2/SKILL.md" ]; then say "OK  $2 skill found in ~/.claude/skills (no zip needed)"; return; fi
    say "NEED_ZIP: put $1 in $WS and run setup again"; MISSING_ZIP=1; return
  fi
  local tmp; tmp=$(mktemp -d)
  unzip -q "$z" -d "$tmp" || { say "could not unzip $z"; return; }
  local top; top=$(find "$tmp" -mindepth 1 -maxdepth 1 -type d | head -1)
  rm -rf "$dest"; mkdir -p "$SK"
  cp -R "$top/$3" "$dest"
  rm -rf "$tmp"
  say "OK  $2 skill installed from $(basename "$z")"
}
MISSING_ZIP=0
unpack "claude-copy-style*.zip" copy-video-style ".claude/skills/copy-video-style"
unpack "claude-video-effects*.zip" effects "."

# effects: its own Python environment (numpy, opencv, mediapipe)
FX="$SK/effects"; [ -f "$FX/SKILL.md" ] || FX="$HOME/.claude/skills/effects"
if [ -f "$FX/scripts/setup.sh" ]; then
  say "-- preparing the effects skill (1-3 minutes the first time)"
  bash "$FX/scripts/setup.sh" | tail -1
fi

# copy-video-style: HyperFrames + its render browser (one ~200 MB download the first time)
CS="$SK/copy-video-style"; [ -f "$CS/SKILL.md" ] || CS="$HOME/.claude/skills/copy-video-style"
if [ -f "$CS/kit/style.mjs" ] && command -v node >/dev/null 2>&1; then
  say "-- checking the HyperFrames render engine"
  (cd "$WS" && node "$CS/kit/style.mjs" check --fix 2>&1 | tail -3)
fi

# ---------------------------------------------------------------- 4. the work folder
mkdir -p "$WS/Claude-video-edit/reels" "$WS/Claude-video-edit/asset-library"
[ -f "$WS/Claude-video-edit/settings.json" ] || python3 -I "$KIT" settings >/dev/null

# ---------------------------------------------------------------- 5. optional: personal install
if [ $GLOBAL = 1 ]; then
  mkdir -p "$HOME/.claude/skills" "$HOME/.config/reel-studio"
  for s in edit-reel copy-edit copy-video-style effects; do
    [ -d "$SK/$s" ] && { rm -rf "$HOME/.claude/skills/$s"; cp -R "$SK/$s" "$HOME/.claude/skills/$s"; }
  done
  echo "$WS" > "$HOME/.config/reel-studio/workspace"
  [ -f "$HOME/.claude/skills/effects/scripts/setup.sh" ] && bash "$HOME/.claude/skills/effects/scripts/setup.sh" | tail -1
  say "OK  skills copied to ~/.claude/skills; reels still save in $WS/Claude-video-edit"
fi

say "== check"
python3 -I "$KIT" check
