#!/bin/bash
# 自动部署脚本：每分钟由 cron 运行
# - 代码有新提交：git pull + 重新部署 + 重启 Caddy
# - 导航站镜像有新版（GitHub Actions 构建推送到私有仓库）：拉取并更新容器

cd /home/ubuntu/cloud-project-01 || exit 1

git fetch -q origin main
LOCAL=$(git rev-parse HEAD)
REMOTE=$(git rev-parse origin/main)

CODE_CHANGED=0
if [ "$LOCAL" != "$REMOTE" ]; then
  echo "[$(date '+%Y-%m-%d %H:%M:%S')] 发现新提交，开始部署：$REMOTE"
  git pull -q
  CODE_CHANGED=1
fi

# 拉取导航站最新镜像（仓库就在本机，无更新时几乎零成本）
OLD_IMAGE=$(docker inspect -f '{{.Image}}' my-first-site 2>/dev/null)
docker compose pull -q my-site
NEW_IMAGE=$(docker image inspect -f '{{.Id}}' registry.yangshengkai.com/ysk-nav:latest 2>/dev/null)

if [ "$CODE_CHANGED" = "1" ] || [ "$OLD_IMAGE" != "$NEW_IMAGE" ]; then
  if [ "$OLD_IMAGE" != "$NEW_IMAGE" ]; then
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] 导航站镜像有新版，更新容器"
  fi
  docker compose up -d --build
  if [ "$CODE_CHANGED" = "1" ]; then
    docker compose restart caddy
  fi
  echo "[$(date '+%Y-%m-%d %H:%M:%S')] 部署完成"
fi
