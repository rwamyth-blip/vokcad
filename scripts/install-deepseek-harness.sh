#!/usr/bin/env bash
# Download and verify DeepSeek Harness for macOS (Apple Silicon) from the official feed.
#
# The official desktop feeds (checked 2026-12-18) exist only for:
#   win-x64    -> https://download.deepseek.com/dsh-desk/feeds/win-x64/stable.yml
#                 (on Windows use "Install DeepSeek Harness.bat")
#   mac-arm64  -> https://download.deepseek.com/dsh-desk/feeds/mac-arm64/stable-mac.yml
#                 (this script)
# There is no official desktop feed for macOS Intel, Windows arm64, Linux or iOS.
#
# Usage:
#   bash scripts/install-deepseek-harness.sh [--install] [--dry-run] [--channel NAME] [--out DIR]
set -euo pipefail

CHANNEL="stable"
INSTALL=0
DRY_RUN=0
OUT_DIR=""
PLATFORM=""

usage() {
  cat <<'EOF'
DeepSeek Harness downloader (macOS Apple Silicon, official feed)

  --install      extract the verified zip and open the app
  --dry-run      show version/url/size only
  --channel NAME feed channel (default: stable)
  --out DIR      folder for the zip (default: ~/Downloads)
  --platform P   only mac-arm64 is handled here
  -h, --help     this text
EOF
}

while [ $# -gt 0 ]; do
  case "$1" in
    --install) INSTALL=1 ;;
    --dry-run) DRY_RUN=1 ;;
    --channel) CHANNEL="${2:?--channel needs a value}"; shift ;;
    --out) OUT_DIR="${2:?--out needs a value}"; shift ;;
    --platform) PLATFORM="${2:?--platform needs a value}"; shift ;;
    -h|--help) usage; exit 0 ;;
    *) echo "unknown option: $1" >&2; usage >&2; exit 2 ;;
  esac
  shift
done

os_name="$(uname -s)"
arch_name="$(uname -m)"

if [ -z "$PLATFORM" ]; then
  case "$os_name" in
    Darwin)
      if [ "$arch_name" = "arm64" ]; then PLATFORM="mac-arm64"; else PLATFORM="mac-x64"; fi
      ;;
    Linux) PLATFORM="linux-$arch_name" ;;
    MINGW*|MSYS*|CYGWIN*) PLATFORM="win-x64" ;;
    *) PLATFORM="unknown" ;;
  esac
fi

if [ "$PLATFORM" = "win-x64" ]; then
  echo "This is the macOS script. On Windows use: Install DeepSeek Harness.bat" >&2
  exit 1
fi
if [ "$PLATFORM" != "mac-arm64" ]; then
  echo "No official desktop feed for $os_name/$arch_name (found: win-x64, mac-arm64)." >&2
  echo "macOS Intel, Windows arm64, Linux and iOS are not offered by the desktop feed." >&2
  exit 1
fi

FEED="https://download.deepseek.com/dsh-desk/feeds/mac-arm64/${CHANNEL}-mac.yml"
echo
echo "=================================================="
echo "  DeepSeek Harness - macOS arm64 downloader"
echo "=================================================="
echo
echo "  feed    : $FEED"

BODY="$(curl -fsSL --max-time 30 "$FEED")" || { echo "  FAILED: cannot read the feed." >&2; exit 1; }

VERSION="$(printf '%s\n' "$BODY" | sed -n 's/^version:[[:space:]]*//p' | head -n 1)"
URL="$(printf '%s\n' "$BODY" | grep -Eo 'https://download\.deepseek\.com/[^[:space:]]+\.zip' | head -n 1 || true)"
SIZE="$(printf '%s\n' "$BODY" | sed -n 's/^[[:space:]]*size:[[:space:]]*//p' | head -n 1)"
SHA_B64="$(printf '%s\n' "$BODY" | awk '/sha512:/{want=1;next} want && NF {print $1; exit}')"

if [ -z "$VERSION" ] || [ -z "$URL" ] || [ -z "$SIZE" ] || [ -z "$SHA_B64" ]; then
  echo "  FAILED: feed did not contain version/url/size/sha512." >&2
  exit 1
fi

echo "  version : $VERSION"
echo "  url     : $URL"
echo "  size    : $SIZE bytes"
echo "  sha512  : $SHA_B64"

if [ "$DRY_RUN" = "1" ]; then
  echo "  dry run: nothing downloaded."
  exit 0
fi

if [ -z "$OUT_DIR" ]; then OUT_DIR="$HOME/Downloads"; fi
mkdir -p "$OUT_DIR"
FILE="$OUT_DIR/$(basename "$URL")"

size_of() {
  if stat -f%z "$1" >/dev/null 2>&1; then stat -f%z "$1"; else stat -c%s "$1"; fi
}
sha_b64_of() {
  openssl dgst -sha512 -binary "$1" | openssl base64 -A
}

already=0
if [ -f "$FILE" ]; then
  if [ "$(size_of "$FILE")" = "$SIZE" ] && [ "$(sha_b64_of "$FILE")" = "$SHA_B64" ]; then already=1; fi
fi

if [ "$already" = "0" ]; then
  PART="$FILE.part"
  rm -f "$PART"
  echo "  downloading ..."
  curl -fL --retry 3 --progress-bar -o "$PART" "$URL" || { echo "  FAILED: download failed." >&2; exit 1; }
  if [ "$(size_of "$PART")" != "$SIZE" ]; then
    rm -f "$PART"; echo "  FAILED: size mismatch." >&2; exit 1
  fi
  if [ "$(sha_b64_of "$PART")" != "$SHA_B64" ]; then
    rm -f "$PART"; echo "  FAILED: SHA-512 mismatch." >&2; exit 1
  fi
  mv -f "$PART" "$FILE"
fi
echo "  verified SHA-512: $FILE"

if [ "$INSTALL" = "1" ]; then
  DIR="${FILE%.zip}"
  rm -rf "$DIR"; mkdir -p "$DIR"
  unzip -q -o "$FILE" -d "$DIR"
  echo "  extracted to $DIR"
  APP="$(find "$DIR" -maxdepth 4 -name '*.app' -type d 2>/dev/null | head -n 1 || true)"
  if [ -n "$APP" ]; then
    open "$APP" || true
  else
    echo "  no .app found inside the zip; open $DIR and run the app there."
  fi
else
  echo "  installer NOT opened (pass --install to extract and open it)."
fi

echo
echo "  file: $FILE"
echo "  log : $FILE (nothing else written)"
