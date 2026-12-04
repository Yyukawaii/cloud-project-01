#!/bin/bash
# 自动部署脚本（项目 05，项目 07 加 --build）
# 作用：检查 Gitee 仓库有没有新提交，有就自动拉取并重新部署
# 由 cron 每分钟调用一次；没有新提交时直接退出，什么都不做

cd /home/ubuntu/cloud-project-01 || exit 1

git fetch -q origin main

LOCAL=$(git rev-parse HEAD)
REMOTE=$(git rev-parse origin/main)

if [ "$LOCAL" = "$REMOTE" ]; then
    exit 0
fi

echo "[$(date '+%Y-%m-%d %H:%M:%S')] 发现新提交，开始部署：$REMOTE"
git pull
docker compose up -d --build
docker compose restart caddy
echo "[$(date '+%Y-%m-%d %H:%M:%S')] 部署完成"
