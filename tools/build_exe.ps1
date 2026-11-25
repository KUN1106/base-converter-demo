# 把程序打包成单文件 exe（无需安装 Python 即可双击运行）
#
#   pwsh -File tools/build_exe.ps1
#
# 产物：dist/BaseConverterDemo.exe（约 11 MB）
# 依赖：pip install pyinstaller

$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $PSScriptRoot
$icon = Join-Path $root "assets\app.ico"

Set-Location $root
python -m PyInstaller --noconfirm --clean --onefile --windowed `
    --name "BaseConverterDemo" `
    --icon $icon `
    --distpath "dist" `
    --workpath "build" `
    --specpath "build" `
    main.py

Write-Host "`n打包完成：$root\dist\BaseConverterDemo.exe"
