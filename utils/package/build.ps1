# 构建一个单文件的 Windows exe，使用虚拟环境和 PyInstaller

if (1) { # 1. 从当前 Python 环境导出 requirements.txt（过滤掉带路径的包）
    Write-Host "Exporting dependencies from current Python environment..." -ForegroundColor Cyan

    # 导出并过滤：只保留 包名==版本号 格式的行，过滤掉本地路径和 editable 安装
    python -m pip freeze | ForEach-Object {
        # 只保留包含 == 且不包含 @ 和 file:// 的行（标准格式）
        if ($_ -match '^([a-zA-Z0-9_.-]+)==([0-9.]+)$') {
            $_
        }
    } | Out-File -Encoding utf8 requirements.txt
}

if (1) { # 2. 检查 requirements.txt 是否为空
    $reqContent = Get-Content requirements.txt
    if ($reqContent.Count -eq 0) {
        Write-Error "No valid packages found in current environment. Please check your Python environment."
        exit 1
    }
    Write-Host "Found $($reqContent.Count) packages" -ForegroundColor Green
}

if (1) { # 3. 检查当前目录下是否存在 .venv 虚拟环境文件夹, 如果不存在，则使用 python 创建新的虚拟环境
    if (-not (Test-Path .venv)) {
        Write-Host "Creating virtual environment..." -ForegroundColor Cyan
        python -m venv .venv
    }
}

if (1) { # 4. 升级虚拟环境中的 pip 到最新版本
    Write-Host "Upgrading pip in build environment..." -ForegroundColor Cyan
    .venv\Scripts\python -m pip install --upgrade pip
}

if (1) { # 5. 根据 requirements.txt 安装所有项目依赖到虚拟环境
    Write-Host "Installing dependencies to build environment..." -ForegroundColor Cyan
    .venv\Scripts\python -m pip install -r requirements.txt
}

if (1) { # 6. 检查 PyInstaller 是否安装成功
    Write-Host "Checking PyInstaller..." -ForegroundColor Cyan
    $pyinstallerCheck = .venv\Scripts\python -m pip show PyInstaller
    if (-not $pyinstallerCheck) {
        Write-Error "PyInstaller not installed. Please check requirements.txt contains pyinstaller."
        exit 1
    }
}

if (1) { # 7. 执行 build_pkg.py 脚本（通常内部调用 PyInstaller 进行打包）
    Write-Host "Building package..." -ForegroundColor Cyan
    .venv\Scripts\python .\build_pkg.py
}

if (1) { # 8. 输出构建完成信息，告知生成的 exe 文件和完整运行包（zip 压缩包）的位置
    Write-Output "Build finished. See .\dist\test_runner.exe"
    Write-Output "Full runtime bundle generated: .\dist\test_runner_bundle.zip"
}

<# spec方式
    # 或可优化：直接配置spec（不再绕道yml方式），相应修改ps1，生成exe; 然后与保留文件一起打包成zip（保留文件需保持原有目录结构）
    # pyinstaller test_runner.spec 
    # 在build_pkg.py中实现
#>
