# 交付说明

当前交付包包含完整源码、桌面 UI、DOCX 可还原脱敏、PDF 单向脱敏、SQLite 历史/字典、Key 加密、Windows/macOS 打包脚本。

## 已能交付测试的范围

1. 财务用户双击桌面工具后，可以进入简约主界面。
2. DOCX 文件可以识别敏感候选，用户勾选确认后生成脱敏文件和 Key 文件。
3. 使用同一个 Key 密码，可以把脱敏 DOCX 还原。
4. PDF 文字型文件可以单向脱敏。
5. 补充字典可以沉淀内部项目名、公司简称、人名等。
6. 历史记录只记录文件名、hash、路径、数量、版本，不保存原始全文。

## 需要在真实系统上完成的交付动作

- Windows 单 exe：在 Windows 或 GitHub Actions 的 windows-latest 上运行 `packaging/build_windows.ps1`。
- macOS dmg：在 macOS 或 GitHub Actions 的 macos-latest 上运行 `packaging/build_macos.sh`。

当前 Linux 容器无法直接产出 Windows exe / macOS dmg，这是系统平台限制，不是代码缺失。

## 后续建议

- 接入真实合同样本做规则调优。
- 替换 `src/app/assets/custom_dev_qr.png` 为真实定制化开发二维码。
- 如果必须支持扫描件 PDF，再单独接 OCR 插件，避免首版包体过大。
