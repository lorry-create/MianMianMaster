#!/usr/bin/env bash
# 面面俱到（前后端一体 + AI 面试智能体）一键 Docker 部署脚本
# 在腾讯云服务器解压目录中执行：sudo bash setup-server.sh
set -e

NETWORK=mianmian-net
BACKEND_IMAGE=mianmian-backend
BACKEND_CONTAINER=mianmian-backend
FRONTEND_IMAGE=mianmianmaster
FRONTEND_CONTAINER=mianmianmaster
PORT=9011
DATA_DIR=/opt/mianmian-data

echo "==> 1/7 检查 Docker 环境"
if ! command -v docker >/dev/null 2>&1; then
  echo "Docker 未安装，请先安装：sudo apt update && sudo apt install -y docker.io"
  exit 1
fi
if ! systemctl is-active --quiet docker; then
  sudo systemctl start docker
fi

echo "==> 2/7 初始化持久化目录与环境文件 ($DATA_DIR)"
sudo mkdir -p "$DATA_DIR/db" "$DATA_DIR/uploads"
if [ ! -f "$DATA_DIR/.env" ]; then
  RAND_SECRET=$(cat /proc/sys/kernel/random/uuid 2>/dev/null || date +%s%N)
  sudo tee "$DATA_DIR/.env" >/dev/null <<EOF
DATABASE_URL=sqlite:////app/data/mianmian.db
SECRET_KEY=mianmian-prod-${RAND_SECRET}

# 可选：配置服务端默认大模型（不填也可在前端「AI 模型设置」弹窗中配置）
# SMART_LLM_API_KEY=sk-xxxx
# SMART_LLM_BASE_URL=https://api.deepseek.com/v1
# SMART_LLM_MODEL=deepseek-chat
# FAST_LLM_API_KEY=sk-xxxx
# FAST_LLM_BASE_URL=https://api.deepseek.com/v1
# FAST_LLM_MODEL=deepseek-chat
# VOICE_LLM_API_KEY=sk-xxxx
# VOICE_LLM_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
# VOICE_LLM_MODEL=qwen3-omni-flash-2025-12-01
EOF
  echo "已生成默认环境文件: $DATA_DIR/.env（后续如需配置默认大模型 Key，编辑此文件后重启后端容器即可）"
else
  echo "保留已有环境文件: $DATA_DIR/.env"
fi

echo "==> 3/7 创建 Docker 内网 ($NETWORK)"
sudo docker network inspect "$NETWORK" >/dev/null 2>&1 || sudo docker network create "$NETWORK"

echo "==> 4/7 清理旧容器"
sudo docker rm -f "$FRONTEND_CONTAINER" "$BACKEND_CONTAINER" 2>/dev/null || true

echo "==> 5/7 构建并启动后端容器 ($BACKEND_CONTAINER)"
sudo docker build -t "$BACKEND_IMAGE:latest" ./backend
sudo docker run -d \
  --name "$BACKEND_CONTAINER" \
  --network "$NETWORK" \
  --restart unless-stopped \
  --env-file "$DATA_DIR/.env" \
  -v "$DATA_DIR/db:/app/data" \
  -v "$DATA_DIR/uploads:/app/uploads" \
  "$BACKEND_IMAGE:latest"

echo "等待后端服务就绪..."
for i in $(seq 1 20); do
  if sudo docker exec "$BACKEND_CONTAINER" python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=2)" >/dev/null 2>&1; then
    echo "后端启动成功！"
    break
  fi
  sleep 2
done

echo "==> 6/7 构建并启动前端 Nginx 容器 ($FRONTEND_CONTAINER -> 宿主端口 $PORT)"
sudo docker build -t "$FRONTEND_IMAGE:latest" ./frontend
sudo docker run -d \
  --name "$FRONTEND_CONTAINER" \
  --network "$NETWORK" \
  --restart unless-stopped \
  -p ${PORT}:80 \
  "$FRONTEND_IMAGE:latest"

echo "==> 7/7 全链路健康检查"
sleep 3
sudo docker ps --filter "network=$NETWORK" --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}"
echo -n "前端首页检测 (/): "
curl -s -o /dev/null -w "HTTP %{http_code}\n" http://127.0.0.1:${PORT}/ || true
echo -n "后端健康检测 (/health): "
curl -s http://127.0.0.1:${PORT}/health || true
echo ""
echo -n "后端 API 检测 (/api/v1/openapi.json): "
curl -s -o /dev/null -w "HTTP %{http_code}\n" http://127.0.0.1:${PORT}/api/v1/openapi.json || true

echo ""
echo "=========================================================="
echo "部署完成！访问地址：http://81.71.129.36:${PORT}/"
echo "接口文档：http://81.71.129.36:${PORT}/api/v1/openapi.json"
echo "查看后端日志：sudo docker logs -f $BACKEND_CONTAINER"
echo "修改默认大模型密钥：sudo nano $DATA_DIR/.env && sudo docker restart $BACKEND_CONTAINER"
echo "=========================================================="
