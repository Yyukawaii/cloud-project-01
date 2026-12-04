#!/bin/bash
# 备份脚本（项目 06）
# 把服务器上“丢了就没了”的东西打包存到 ~/backups：
# 1) 项目文件夹（含只存在服务器上的 .env 密钥文件）
# 2) Caddy 数据卷（HTTPS 证书）
# 只保留最近 28 天的备份，旧的自动删除

BACKUP_DIR=/home/ubuntu/backups
DATE=$(date '+%Y%m%d-%H%M%S')
mkdir -p "$BACKUP_DIR"

tar czf "$BACKUP_DIR/project-$DATE.tar.gz" -C /home/ubuntu cloud-project-01
echo "项目文件已备份：project-$DATE.tar.gz"

VOLUME=$(docker volume ls --format '{{.Name}}' | grep caddy_data)
if [ -n "$VOLUME" ]; then
    docker run --rm -v "$VOLUME":/data:ro -v "$BACKUP_DIR":/backup alpine tar czf "/backup/caddy-data-$DATE.tar.gz" -C /data .
    echo "证书数据已备份：caddy-data-$DATE.tar.gz"
fi

find "$BACKUP_DIR" -name '*.tar.gz' -mtime +28 -delete
echo "[$(date '+%Y-%m-%d %H:%M:%S')] 备份完成"
