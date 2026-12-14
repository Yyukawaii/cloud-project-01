#!/bin/bash
# 备份脚本（项目 06 建立，项目 10/58 扩充）
# 把服务器上“丢了就没了”的东西打包存到 ~/backups：
# 1) 项目文件夹（含只存在服务器上的 .env、rag-data 笔记、registry-auth）
# 2) Caddy 数据卷（HTTPS 证书）
# 3) 监控的数据卷（kuma_data / grafana_data / prometheus_data）
# 4) MySQL 留言板数据库（mysqldump 导出成 .sql，恢复时导回去）
# 镜像仓库 registry_data 不备份：镜像能靠 CI 从 git 重建，还占几百 MB。
# 只保留最近 28 天的备份，旧的自动删除。
# 任何一步失败都会明确报“备份失败”并以非零码退出，不装没事。

BACKUP_DIR=/home/ubuntu/backups
DATE=$(date '+%Y%m%d-%H%M%S')
mkdir -p "$BACKUP_DIR"
FAIL=0

if tar czf "$BACKUP_DIR/project-$DATE.tar.gz" --exclude='cloud-project-01/rag-data/cache' -C /home/ubuntu cloud-project-01; then
    echo "项目文件已备份：project-$DATE.tar.gz"
else
    echo "备份失败：项目文件打包出错（常见原因：rag-data 属主不对）"
    FAIL=1
fi

for NAME in caddy_data kuma_data grafana_data prometheus_data; do
    VOLUME=$(docker volume ls --format '{{.Name}}' | grep "$NAME")
    if [ -n "$VOLUME" ]; then
        if docker run --rm -v "$VOLUME":/data:ro -v "$BACKUP_DIR":/backup alpine tar czf "/backup/$NAME-$DATE.tar.gz" -C /data .; then
            echo "数据卷已备份：$NAME-$DATE.tar.gz"
        else
            echo "备份失败：数据卷 $NAME 打包出错"
            FAIL=1
        fi
    else
        echo "备份失败：找不到数据卷 $NAME"
        FAIL=1
    fi
done

# 数据库不直接打包数据卷（运行中打包可能不一致），用 mysqldump 逻辑导出
# 密码从 MySQL 容器自己的环境变量里取，不写死在脚本里
if docker ps --format '{{.Names}}' | grep -qx my-mysql; then
    if docker exec my-mysql sh -c 'mysqldump -uroot -p"$MYSQL_ROOT_PASSWORD" --single-transaction guestbook' | gzip > "$BACKUP_DIR/guestbook-db-$DATE.sql.gz"; then
        echo "数据库已备份：guestbook-db-$DATE.sql.gz"
    else
        echo "备份失败：数据库导出出错"
        FAIL=1
    fi
else
    echo "备份失败：my-mysql 容器不在运行"
    FAIL=1
fi

find "$BACKUP_DIR" \( -name '*.tar.gz' -o -name '*.sql.gz' \) -mtime +28 -delete

if [ "$FAIL" -ne 0 ]; then
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] 备份失败（见上）"
    exit 1
fi
echo "[$(date '+%Y-%m-%d %H:%M:%S')] 备份完成"
