$ErrorActionPreference = "Stop"
$env:PYTHONIOENCODING = "utf-8"
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m PyInstaller --noconfirm --clean --windowed --onefile `
  --name "合同脱敏工具" `
  --add-data "src/app/assets;app/assets" `
  src/main.py
Write-Host "Windows single exe generated in dist/"
