#!/usr/bin/env bash
#
# start_server.sh
# 启动 Calorie 算法 gRPC 服务 (Linux)。
#
# 用法:
#   ./start_server.sh                       # 默认 0.0.0.0:50051, 10 worker
#   ./start_server.sh -p 50052 -w 20        # 自定义端口和线程数
#
set -euo pipefail

HOST="0.0.0.0"
PORT=50051
WORKERS=10

usage() {
    echo "用法: $0 [-h HOST] [-p PORT] [-w WORKERS]"
    echo "  -h  监听地址 (默认 0.0.0.0)"
    echo "  -p  监听端口 (默认 50051)"
    echo "  -w  工作线程数 (默认 10)"
    exit 0
}

while getopts "h:p:w:" opt; do
    case "$opt" in
        h) HOST="$OPTARG" ;;
        p) PORT="$OPTARG" ;;
        w) WORKERS="$OPTARG" ;;
        *) usage ;;
    esac
done

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PYTHON_DIR="$SCRIPT_DIR/python"
REQUIREMENTS="$PYTHON_DIR/requirements.txt"
SERVER_SCRIPT="$PYTHON_DIR/server.py"

# 检查 python3
if ! command -v python3 &>/dev/null; then
    echo "[ERROR] 未找到 python3, 请先安装 Python 3.10+。" >&2
    exit 1
fi
echo "[INFO] Python: $(python3 --version)"

# 检查依赖
echo "[INFO] 检查 Python 依赖..."
if ! python3 -c "import grpc, grpc_reflection" 2>/dev/null; then
    echo "[INFO] 安装依赖: pip install -r requirements.txt"
    python3 -m pip install -r "$REQUIREMENTS"
else
    echo "[INFO] 依赖已就绪, 跳过安装。"
fi

# 检查算法库
ARCH="$(uname -m)"
case "$ARCH" in
    x86_64)  LIB_DIR="$SCRIPT_DIR/alg/libs/linux_x86_64" ;;
    aarch64) LIB_DIR="$SCRIPT_DIR/alg/libs/linux_aarch64" ;;
    arm64)   LIB_DIR="$SCRIPT_DIR/alg/libs/linux_aarch64" ;;
    *)
        echo "[ERROR] 不支持的架构: $ARCH" >&2
        exit 1
        ;;
esac

if [ ! -d "$LIB_DIR" ]; then
    echo "[ERROR] 算法库目录不存在: $LIB_DIR" >&2
    exit 1
fi
SO_FILE="$(ls "$LIB_DIR"/*.so 2>/dev/null | head -n1 || true)"
if [ -z "$SO_FILE" ]; then
    echo "[ERROR] 在 $LIB_DIR 中未找到算法库 .so 文件。" >&2
    exit 1
fi
echo "[INFO] 算法库: $(basename "$SO_FILE")"

echo ""
echo "========================================"
echo " 启动 Calorie Alg gRPC Server"
echo " 地址: $HOST : $PORT"
echo " 工作线程: $WORKERS"
echo "========================================"
echo ""

cd "$PYTHON_DIR"
exec python3 "$SERVER_SCRIPT" --host "$HOST" --port "$PORT" --workers "$WORKERS"
