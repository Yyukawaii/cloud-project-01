#!/bin/bash
# 备份脚本（项目 06 建立，项目 10 扩充）
# 把服务器上“丢了就没了”的东西打包存到 ~/backups：
# 1) 项目文件夹（含只存在服务器上的 .env、rag-data 笔记、registry-auth）
# 2) Caddy 数据卷（HTTPS 证书）
# 3) 私有镜像仓库和监控的数据卷（registry_data / kuma_data / grafana_data / prometheus_data）
# 4) MySQL 留言板数据库（mysqldump 导出成 .sql，恢复时导回去）
# 只保留最近 28 天的备份，旧的自动删除

BACKUP_DIR=/home/ubuntu/backups
DATE=$(date '+%Y%m%d-%H%M%S')
mkdir -p "$BACKUP_DIR"

tar czf "$BACKUP_DIR/project-$DATE.tar.gz" --exclude='cloud-project-01/rag-data/cache' -C /home/ubuntu cloud-project-01
echo "项目文件已备份：project-$DATE.tar.gz"

for NAME in caddy_data registry_data kuma_data grafana_data prometheus_data; do
    VOLUME=$(docker volume ls --format '{{.Name}}' | grep "$NAME")
    if [ -n "$VOLUME" ]; then
        docker run --rm -v "$VOLUME":/data:ro -v "$BACKUP_DIR":/backup alpine tar czf "/backup/$NAME-$DATE.tar.gz" -C /data .
        echo "数据卷已备份：$NAME-$DATE.tar.gz"
    fi
done

# 数据库不直接打包数据卷（运行中打包可能不一致），用 mysqldump 逻辑导出
# 密码从 MySQL 容器自己的环境变量里取，不写死在脚本里
if docker ps --format '{{.Names}}' | grep -qx my-mysql; then
    docker exec my-mysql sh -c 'mysqldump -uroot -p"$MYSQL_ROOT_PASSWORD" --single-transaction guestbook' | gzip > "$BACKUP_DIR/guestbook-db-$DATE.sql.gz"
    echo "数据库已备份：guestbook-db-$DATE.sql.gz"
fi

find "$BACKUP_DIR" \( -name '*.tar.gz' -o -name '*.sql.gz' \) -mtime +28 -delete
echo "[$(date '+%Y-%m-%d %H:%M:%S')] 备份完成"
