#!/usr/bin/env bash
set -euo pipefail
export PYTHONIOENCODING=utf-8
python3 -m pip install --upgrade pip
python3 -m pip install -r requirements.txt
python3 -m pip install create-dmg
python3 -m PyInstaller --noconfirm --clean --windowed --name "合同脱敏工具" \
  --add-data "src/app/assets:app/assets" \
  src/main.py
mkdir -p release
if command -v create-dmg >/dev/null 2>&1; then
  create-dmg "dist/合同脱敏工具.app" release/合同脱敏工具.dmg || true
else
  echo "create-dmg not found; app generated in dist/"
fi
