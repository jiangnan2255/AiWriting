#!/bin/bash

# 文章写作助手 API 启动脚本

set -e  # 遇到错误时退出

echo "=========================================="
echo "  文章写作助手 API 服务启动脚本"
echo "=========================================="

# 颜色定义
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# 检查 Python 环境
echo -e "${YELLOW}[1/6] 检查 Python 环境...${NC}"
if ! command -v python3 &> /dev/null; then
    echo -e "${RED}Python 3 未安装，请先安装 Python 3.8+${NC}"
    exit 1
fi

PYTHON_VERSION=$(python3 --version | cut -d " " -f 2 | cut -d "." -f 1,2)
echo -e "${GREEN}✓ Python 版本: $PYTHON_VERSION${NC}"

# 检查虚拟环境
echo -e "${YELLOW}[2/6] 检查虚拟环境...${NC}"
if [ ! -d "venv" ]; then
    echo "创建虚拟环境..."
    python3 -m venv venv
    echo -e "${GREEN}✓ 虚拟环境创建成功${NC}"
else
    echo -e "${GREEN}✓ 虚拟环境已存在${NC}"
fi

# 激活虚拟环境
echo "激活虚拟环境..."
source venv/bin/activate
echo -e "${GREEN}✓ 虚拟环境已激活${NC}"

# 安装依赖
echo -e "${YELLOW}[3/6] 检查并安装依赖...${NC}"
if [ -f "requirements.txt" ]; then
    echo "安装依赖包..."
    pip install -q -r requirements.txt
    echo -e "${GREEN}✓ 依赖安装完成${NC}"
else
    echo -e "${RED}requirements.txt 文件不存在${NC}"
    exit 1
fi

# 检查环境变量文件
echo -e "${YELLOW}[4/6] 检查环境变量配置...${NC}"
if [ ! -f ".env" ]; then
    if [ -f ".env.example" ]; then
        echo "创建 .env 文件从示例..."
        cp .env.example .env
        echo -e "${YELLOW}⚠ 请编辑 .env 文件并配置必要的环境变量${NC}"
    else
        echo -e "${YELLOW}⚠ .env 文件不存在，使用默认配置${NC}"
    fi
else
    echo -e "${GREEN}✓ .env 文件已存在${NC}"
fi

# 创建必要的目录
echo -e "${YELLOW}[5/6] 创建必要的目录...${NC}"
mkdir -p data/local_docs
mkdir -p data/youdao_notes
mkdir -p logs
echo -e "${GREEN}✓ 目录创建完成${NC}"

# 检查 Qdrant 服务
echo -e "${YELLOW}[6/6] 检查 Qdrant 服务...${NC}"
QDRANT_URL=${QDRANT_URL:-http://localhost:6333}
if curl -fsS "$QDRANT_URL/collections" > /dev/null 2>&1; then
    echo -e "${GREEN}✓ Qdrant 服务运行中${NC}"
else
    echo -e "${YELLOW}⚠ Qdrant 服务未运行，请先启动 Qdrant${NC}"
    echo "   启动命令: docker run -p 6333:6333 qdrant/qdrant"
fi

# 启动 API 服务
echo ""
echo "=========================================="
echo -e "${GREEN}  启动 API 服务${NC}"
echo "=========================================="
echo ""
echo "服务地址: http://localhost:8000"
echo "API 文档: http://localhost:8000/docs"
echo "ReDoc 文档: http://localhost:8000/redoc"
echo ""
echo -e "${YELLOW}按 Ctrl+C 停止服务${NC}"
echo ""

# 启动 FastAPI 服务
python3 -m uvicorn src.api.app:app \
    --host 0.0.0.0 \
    --port 8000 \
    --reload \
    --log-level info
