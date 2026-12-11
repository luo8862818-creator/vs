﻿#Requires -Version 5.1
<#
.SYNOPSIS
    启动 Calorie 算法 gRPC 服务 (Windows PowerShell)。
.DESCRIPTION
    检查 Python 环境、安装依赖、启动 gRPC 服务端。
.PARAMETER BindHost
    监听地址, 默认 0.0.0.0。
.PARAMETER Port
    监听端口, 默认 50051。
.PARAMETER Workers
    工作线程数, 默认 10。
.EXAMPLE
    .\start_server.ps1
    .\start_server.ps1 -Port 50052 -Workers 20
#>
param(
    [string]$BindHost = "0.0.0.0",
    [int]$Port = 50051,
    [int]$Workers = 10
)

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$PythonDir = Join-Path $ScriptDir "python"
$Requirements = Join-Path $PythonDir "requirements.txt"
$ServerScript = Join-Path $PythonDir "server.py"

# 检查 Python
$pythonCmd = Get-Command python -ErrorAction SilentlyContinue
if (-not $pythonCmd) {
    Write-Error "未找到 python 命令, 请先安装 Python 3.10+ 并加入 PATH。"
    exit 1
}
Write-Host "Python: $($pythonCmd.Source)" -ForegroundColor Cyan
& python --version

# 检查依赖 (若已安装则跳过 pip install, 加速启动)
Write-Host "检查 Python 依赖..." -ForegroundColor Cyan
$depsOk = $false
$null = & python -c "import grpc, grpc_reflection" 2>&1
if ($LASTEXITCODE -eq 0) {
    $depsOk = $true
}

if (-not $depsOk) {
    Write-Host "安装依赖: pip install -r requirements.txt" -ForegroundColor Yellow
    & python -m pip install -r $Requirements
    if ($LASTEXITCODE -ne 0) {
        Write-Error "依赖安装失败。"
        exit 1
    }
} else {
    Write-Host "依赖已就绪, 跳过安装。" -ForegroundColor Green
}

# 检查算法库是否存在
$WinLibDir = Join-Path $ScriptDir "alg\libs\win"
if (-not (Test-Path $WinLibDir)) {
    Write-Error "算法库目录不存在: $WinLibDir"
    exit 1
}
$dll = Get-ChildItem -Path $WinLibDir -Filter "*.dll" | Select-Object -First 1
if (-not $dll) {
    Write-Error "在 $WinLibDir 中未找到算法库 DLL。"
    exit 1
}
Write-Host "算法库: $($dll.Name)" -ForegroundColor Cyan

Write-Host ""
Write-Host "========================================" -ForegroundColor Green
Write-Host " 启动 Calorie Alg gRPC Server" -ForegroundColor Green
Write-Host " 地址: $BindHost : $Port" -ForegroundColor Green
Write-Host " 工作线程: $Workers" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Green
Write-Host ""

# 启动服务 (前台运行)
Set-Location $PythonDir
& python $ServerScript --host $BindHost --port $Port --workers $Workers
