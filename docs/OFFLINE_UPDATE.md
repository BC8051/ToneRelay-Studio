# ToneRelay 2.0.0-beta.1 離線更新包

完整 2.0.0-beta.1 ZIP 可直接解壓執行。這份較小的更新包適合已下載對應版 ToneRelay 1.8.1 ZIP 的使用者。不需要另外安裝 Python 或下載模型。

1. 解壓縮這個更新包。
2. 準備仍帶原始檔名的 1.8.1 ZIP。其 SHA‑256 會由更新工具檢查。
3. 在解壓後的更新目錄中開啟終端機，使用 1.8.1 自帶的 Python。指令中的路徑請換成 1.8.1 所在位置。

**Apple Silicon**

```sh
"/Applications/ToneRelay.app/Contents/Resources/runtime/python/bin/python3.12" \
  apply_update.py "/path/to/ToneRelay_1.8.1_Mac_AppleSilicon.zip"
```

**Intel Mac**

```sh
"/Applications/ToneRelay.app/Contents/Resources/runtime/python/bin/python3.12" \
  apply_update.py "/path/to/ToneRelay_1.8.1_Mac_Intel.zip"
```

**Windows PowerShell**

```powershell
& "C:\path\to\ToneRelay\runtime\python\python.exe" ".\apply_update.py" "C:\path\to\ToneRelay_1.8.1_Windows_x64.zip"
```

會在目前目錄產生新版 ZIP。解壓後使用 `ToneRelay.app` 或 `ToneRelay.exe`。更新工具保留原 ZIP 和原安裝，也保留 Mac 的簽章資源。重壓縮後的 ZIP 整體 SHA‑256 可能因 zlib 版本而異，程式封裝的成員內容和檔案權限相同。

原版 ZIP 可取自 [Apple Silicon 1.8.1](https://github.com/BC8051/Huewright-Studio/releases/download/v1.8.1/ToneRelay_1.8.1_Mac_AppleSilicon.zip)、[Intel Mac 1.8.1](https://github.com/BC8051/Huewright-Studio/releases/download/v1.8.1/ToneRelay_1.8.1_Mac_Intel.zip) 或 [Windows x64 1.8.1](https://github.com/BC8051/Huewright-Studio/releases/download/v1.8.1/ToneRelay_1.8.1_Windows_x64.zip)。
