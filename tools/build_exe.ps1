# 把程序打包成单文件 exe（无需安装 Python 即可双击运行）
#
#   pwsh -File tools/build_exe.ps1
#
# 如果系统默认的 python 不是你想用的那个，可以先指定解释器：
#   $env:PYTHON = "C:\路径\python.exe"
#
# 产物：dist/进位制转换步骤演示器.exe（约 12 MB）
# 依赖：pip install pyinstaller

$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $PSScriptRoot
$icon = Join-Path $root "assets\app.ico"
$python = if ($env:PYTHON) { $env:PYTHON } else { "python" }
$name = "进位制转换步骤演示器"

Set-Location $root
& $python -m PyInstaller --noconfirm --clean --onefile --windowed `
    --name $name `
    --icon $icon `
    --distpath "dist" `
    --workpath "build" `
    --specpath "build" `
    main.py

Write-Host ""
Write-Host "打包完成：$root\dist\$name.exe"
