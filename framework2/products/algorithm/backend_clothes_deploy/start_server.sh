#!/usr/bin/env bash
# AGLW-11: Linux 一键启动脚本（x86_64 / ARM64 自动选库）
set -euo pipefail
cd "$(dirname "$0")"

ADDR_HOST=${1:-0.0.0.0}
ADDR_PORT=${2:-50051}
WORKERS=${3:-10}

# 检查 Python
if ! command -v python3 >/dev/null; then
  echo "[ERROR] python3 not found" >&2
  exit 1
fi

# 检查算法库按架构选
ARCH=$(uname -m)
case "$ARCH" in
  x86_64|amd64)   LIBDIR=linux_x86_64 ;;
  aarch64|arm64)  LIBDIR=linux_aarch64 ;;
  *) echo "[ERROR] unsupported arch: $ARCH" >&2; exit 1 ;;
esac
ALG_SO="releases/v1.2.37/alg/libs/${LIBDIR}/libcalorie_alg_python_V1.2.37.so"
if [ ! -f "$ALG_SO" ]; then
  echo "[ERROR] alg lib missing: $ALG_SO" >&2
  exit 1
fi

# 依赖
python3 -c "import grpc, grpc_reflection, yaml" 2>/dev/null || pip3 install -q -r requirements.txt

echo "[INFO] starting gRPC server on ${ADDR_HOST}:${ADDR_PORT} workers=${WORKERS} arch=${ARCH}"
exec python3 releases/v1.2.37/python/server.py \
  --host "$ADDR_HOST" --port "$ADDR_PORT" --workers "$WORKERS"
