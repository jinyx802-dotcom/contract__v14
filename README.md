# 合同脱敏工具 V14 · 离线安全版

本项目是一个面向财务、合同处理人员、内部管理员的本地离线合同脱敏桌面工具。

核心定位：**本地离线、安全可靠、普通人双击即用、支持人工确认、支持可还原脱敏**。

## 已实现功能

- Windows/macOS 桌面 UI，基于 PySide6/Qt Widgets。
- 启动动画：展示离线安全、规则加载、进入工作台。
- 一键脱敏：支持 DOCX 识别、候选确认、生成脱敏 DOCX、生成加密 Key。
- 一键还原：支持通过脱敏 DOCX + Key 文件 + 密码还原 DOCX。
- PDF 单向脱敏：支持文字型 PDF 的真正 redaction，不只是画黑框。
- 脱敏补充字典：SQLite 本地保存，支持新增、停用/启用、删除、批量粘贴导入、CSV 导出。
- 历史记录：SQLite 本地保存处理记录，不保存原始合同全文。
- 加密 Key：PBKDF2-SHA256 + AES-GCM，Key 文件不明文保存原始敏感内容。
- 原生保存窗口：不依赖 WebView/浏览器下载。
- 打包脚本：Windows 单 exe、macOS app/dmg、GitHub Actions。

## 不保存内容

- 不保存原始合同文件。
- 不保存原始合同全文。
- 不保存未勾选的敏感内容。
- 不联网、不上传。

## 本地开发运行

```bash
python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python src/main.py
```

## Windows 打包

```powershell
./packaging/build_windows.ps1
```

输出：`dist/合同脱敏工具.exe`

## macOS 打包

```bash
chmod +x packaging/build_macos.sh
./packaging/build_macos.sh
```

输出：

- `dist/合同脱敏工具.app`
- `release/合同脱敏工具.dmg`

## 目录说明

```text
src/main.py                         程序入口
src/app/config.py                   本地目录、版本配置
src/app/storage.py                  SQLite 初始化与数据访问
src/app/models.py                   数据模型
src/app/engine/scanner.py           识别引擎统一入口
src/app/engine/rules.py             规则、上下文、公司名、地址识别
src/app/engine/dictionary.py        补充字典识别
src/app/engine/docx_processor.py    DOCX 抽取、脱敏、还原
src/app/engine/pdf_processor.py     PDF 文字型 redaction
src/app/engine/key_crypto.py        Key 加密/解密
src/app/ui/main_window.py           主窗口
src/app/ui/dictionary_dialog.py     字典弹窗
src/app/ui/history_dialog.py        历史记录弹窗
```

## 重要边界

- `.docx` 是首要完整支持格式。
- `.doc` 暂不直接解析，建议用户另存为 `.docx`。
- PDF 目前定位为单向脱敏，不支持 Key 还原。
- 扫描件 PDF/OCR 暂不内置，避免包体过大；后续可做插件式增强。

## 建议上线流程

1. 在 Windows 电脑执行 `packaging/build_windows.ps1` 生成单 exe。
2. 在 macOS 电脑执行 `packaging/build_macos.sh` 生成 app/dmg。
3. 用真实但可公开的脱敏测试合同做验收。
4. 重点验证：识别结果、勾选确认、脱敏文件、Key 还原、历史记录、字典命中。
# contract__v14
