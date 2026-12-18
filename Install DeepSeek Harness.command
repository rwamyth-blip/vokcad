#!/usr/bin/env bash
# macOS double-click launcher for the DeepSeek Harness downloader.
cd "$(dirname "$0")" || exit 1
bash ./scripts/install-deepseek-harness.sh "$@"
status=$?
echo
read -n 1 -s -r -p "Press any key to close..."
exit $status
