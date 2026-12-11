# 轻量级的处理，只是编译打包相关包，假设环境已经正确安装，并激活，不重新建立环境
# 定义变量
# 产品主路径，该路径下包含spec文件，以及相应要打包的python文件 
$PRODUCT = ".\framework2\products\cloud\vitalcare\mini program"
# 打包后的输出路径，相对于build_all.ps1所在目录(vs)
$DEST = "dist\mini_program"
# spec文件名
$SPEC_FILE  = "cloud_test.spec"

# 执行 PyInstaller，参数中的路径用双引号括起以处理空格
& pyinstaller --distpath $DEST "$PRODUCT\$SPEC_FILE"