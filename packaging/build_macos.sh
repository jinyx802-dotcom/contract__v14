#!/usr/bin/env bash
set -euo pipefail

APP_NAME="合同脱敏工具"
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

export PYTHONIOENCODING=utf-8

python3 -m pip install --upgrade pip
python3 -m pip install -r requirements.txt

python3 -m PyInstaller --noconfirm --clean --windowed --name "$APP_NAME" \
  --add-data "src/app/assets:app/assets" \
  src/main.py

APP_PATH="dist/${APP_NAME}.app"
if [[ ! -d "$APP_PATH" ]]; then
  echo "ERROR: app not generated: $APP_PATH" >&2
  exit 1
fi

mkdir -p release build/dmg-root
rm -rf build/dmg-root/*
rm -f "release/${APP_NAME}.dmg"

cp -R "$APP_PATH" "build/dmg-root/"
ln -s /Applications "build/dmg-root/Applications"

hdiutil create \
  -volname "$APP_NAME" \
  -srcfolder "build/dmg-root" \
  -ov \
  -format UDZO \
  "release/${APP_NAME}.dmg"

echo "macOS app generated: $APP_PATH"
echo "macOS dmg generated: release/${APP_NAME}.dmg"