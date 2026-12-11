# UTF-8 with BOM
# 根目录构建脚本 - 调用 utils/package 目录下的构建脚本

Write-Output "执行打包脚本..."
Write-Output ""

# 进入打包目录
Push-Location utils/package

# 执行构建
& .\build.ps1

# 返回根目录
Pop-Location

Write-Output ""
Write-Output "✓ 打包完成！可执行文件位置: utils/package/dist/test_runner.exe"
Write-Output "✓ 完整运行包位置: utils/package/dist/test_runner_bundle.zip"
