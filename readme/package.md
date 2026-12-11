# 功能说明

把 Python 脚本打包成 Windows 下的单文件可执行程序（exe）。
-- 屏蔽核心代码（必要的依赖代码还是需要提供的 [conftest.py、errcode.py、framework1.py、sanmu.py]）（可能随框架变化而变化）
-- 配置文件一起打包

# 项目结构

├── build.ps1                   # 根目录构建脚本（调用 utils/package 中的脚本）
└── utils/
    └── package/
        ├── build.ps1           # 实际构建脚本
        ├── test_runner.py
        ├── build_pkg.py
        └── build_pkg.yml       # 配置文件

# 准备

## 确保最小包

确保环境中没有不必要的依赖
- conda create -n tmp python=3.12 --no-default-packages # 创建空环境
- conda activate tmp
- python -B -m pytest
- pip install ... （pyyaml/allure-pytest/pytest-yaml-sanmu）# 缺啥补啥

## 补PyInstaller漏包

PyInstaller可能漏包：PyInstaller 在打包时虽然会尝试自动分析代码中的 import 语句，但有些库的导入方式比较特殊（比如动态导入、插件机制），PyInstaller 可能检测不到，导致生成的 exe 运行时报 ModuleNotFoundError 错误。

不同的工程项目，随着环境依赖变化，可能需要进行相应配置。（待进一步验证，可能与框架有关，框架变化时需要，一般情况下可能不需要）

- pip install PyInstaller
- 打包
- 验证
- 补包 [](..\utils\package\build_pkg.yml)
    - 报缺‘paho', 实补paho、paho.mqtt、paho.mqtt.client（可查看实际代码中的import语句）

# 打包（在 PowerShell 中执行）

实际是两步
- 生成exe
- 和保留文件一起打包zip

```powershell
# 在根目录执行（自动调用 utils/package 的构建脚本）
.\build.ps1

# 工程更新时
直接再次运行即可。（无需清除历史构建）
```

# 运行

```powershell
# 在根目录执行（方便调试）
.\utils\package\dist\test_runner.exe

# 或解包，直接在根目录下运行 
空白 > 右键 > 在终端中打开
.\test_runner.exe
```

# 运行（已调通）

- .\test_runner.exe -k 'r86 and i22'

# 更新日志

- 2026-00-00
  - 首版调通，建立基线
- 2026-06-00
  - 随框架变化更新
- 2026-06-23
  - requirements.txt自动导出
  - 打包参数可配置（解决PyInstaller漏包问题）

# 其他

- .spec文件，pyinstaller用，在这里定义各个模块打包的规则；（.spec本质也是python文件，可以进行调试）
- rebuild_all.ps1，彻底重新打包，包括打包环境的重建，重新安装依赖包，然后重新打包；
- build_all.ps1，轻量级的打包，不重新构建环境，假设已经安装和处于正确的环境
