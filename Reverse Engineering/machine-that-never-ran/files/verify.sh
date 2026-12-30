#!/bin/sh
# Solve, then feed the tray to the real binary (Linux x86-64 / WSL).
cd "$(dirname "$0")" || exit 1
tmp=$(mktemp) && cp the-machine "$tmp" && chmod +x "$tmp"
python3 solve.py the-machine 2>/dev/null | "$tmp"
rm -f "$tmp"
