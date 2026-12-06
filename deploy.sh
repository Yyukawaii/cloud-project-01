#!/bin/bash
# 自动部署脚本 v3：代码有新提交，或任一自研镜像有新版本时，自动更新。
# 四个自研镜像（nav/blog/guestbook/rag）全部由 GitHub Actions 构建并推送到私有仓库，
# 服务器只拉取、不构建（项目16 起）。
cd /home/ubuntu/cloud-project-01 || exit 1

git fetch -q origin main
LOCAL=$(git rev-parse HEAD)
REMOTE=$(git rev-parse origin/main)

NEED_UP=0
if [ "$LOCAL" != "$REMOTE" ]; then
  echo "[$(date '+%Y-%m-%d %H:%M:%S')] 发现新提交，开始部署：${REMOTE:0:7}"
  git pull -q origin main
  NEED_UP=1
  CODE_CHANGED=1
fi

# 拉取四个自研服务的最新镜像
docker compose pull -q my-site blog guestbook rag 2>/dev/null

# 逐个对比：容器正在用的镜像 ID 与本地最新镜像 ID 不一致，就需要更新
check_image() {
  local container=$1 image=$2
  local running latest
  running=$(docker inspect -f '{{.Image}}' "$container" 2>/dev/null)
  latest=$(docker image inspect -f '{{.Id}}' "$image" 2>/dev/null)
  if [ -n "$running" ] && [ -n "$latest" ] && [ "$running" != "$latest" ]; then
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] $container 有新镜像，准备更新"
    NEED_UP=1
  fi
}
check_image my-first-site registry.yangshengkai.com/ysk-nav:latest
check_image my-blog registry.yangshengkai.com/ysk-blog:latest
check_image my-guestbook registry.yangshengkai.com/ysk-guestbook:latest
check_image my-rag registry.yangshengkai.com/ysk-rag:latest

if [ "$NEED_UP" = "1" ]; then
  docker compose up -d
  if [ "$CODE_CHANGED" = "1" ]; then
    docker compose restart caddy
  fi
  echo "[$(date '+%Y-%m-%d %H:%M:%S')] 部署完成"
fi
