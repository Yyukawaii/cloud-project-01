#!/bin/bash
# 自动部署脚本 v4：代码有新提交，或任一自研镜像有新版本时，自动更新。
# 四个自研镜像（nav/blog/guestbook/rag）全部由 GitHub Actions 构建并推送到私有仓库，
# 服务器只拉取、不构建（项目16 起）。
# v5（2026-12-20）：git fetch 先重试 3 次；同一故障连续失败 5 次才告警，
# 恢复通知只在告警过之后发，避免网络抖动吃光 ServerChan 免费额度。
cd /home/ubuntu/cloud-project-01 || exit 1

STATE_FILE=.deploy-state
PAUSE_FILE=.deploy-pause

# 仓库月度清理会短暂停仓库，它在场时本轮直接跳过，不误报
[ -f "$PAUSE_FILE" ] && exit 0

log() { echo "[$(date '+%Y-%m-%d %H:%M:%S')] $*"; }

# 方糖 SendKey 只存在服务器 .env 里
SENDKEY=$(grep -E '^SERVERCHAN_SENDKEY=' .env 2>/dev/null | tail -1 | cut -d= -f2-)
alert() {
  [ -z "$SENDKEY" ] && return 0
  curl -s -m 10 "https://sctapi.ftqq.com/${SENDKEY}.send" \
    --data-urlencode "title=$1" --data-urlencode "desp=$2" >/dev/null 2>&1
}

FAIL=""
note_fail() {
  FAIL="${FAIL:+$FAIL; }$1"
  log "部署失败：$1"
}

FETCH_OK=0
for i in 1 2 3; do
  if git fetch -q origin main; then FETCH_OK=1; break; fi
  sleep 5
done
[ "$FETCH_OK" = "1" ] || note_fail "git fetch 失败（网络或 Gitee 异常）"
LOCAL=$(git rev-parse HEAD)
REMOTE=$(git rev-parse origin/main)

NEED_UP=0
CODE_CHANGED=0
if [ "$LOCAL" != "$REMOTE" ]; then
  log "发现新提交，开始部署：${REMOTE:0:7}"
  if git pull -q origin main; then
    NEED_UP=1
    CODE_CHANGED=1
  else
    note_fail "git pull 失败"
  fi
fi

# 拉取四个自研服务的最新镜像（不再吞掉报错）
if ! PULL_OUT=$(docker compose pull -q my-site blog guestbook rag 2>&1); then
  note_fail "镜像拉取失败：$(echo "$PULL_OUT" | tail -1)"
fi

# 逐个对比：容器正在用的镜像 ID 与本地最新镜像 ID 不一致，就需要更新
check_image() {
  local container=$1 image=$2
  local running latest
  running=$(docker inspect -f '{{.Image}}' "$container" 2>/dev/null)
  latest=$(docker image inspect -f '{{.Id}}' "$image" 2>/dev/null)
  if [ -n "$running" ] && [ -n "$latest" ] && [ "$running" != "$latest" ]; then
    log "$container 有新镜像，准备更新"
    NEED_UP=1
  fi
}
check_image my-first-site registry.yangshengkai.com/ysk-nav:latest
check_image my-blog registry.yangshengkai.com/ysk-blog:latest
check_image my-guestbook registry.yangshengkai.com/ysk-guestbook:latest
check_image my-rag registry.yangshengkai.com/ysk-rag:latest

if [ "$NEED_UP" = "1" ]; then
  if docker compose up -d; then
    if [ "$CODE_CHANGED" = "1" ]; then
      docker compose restart caddy || note_fail "Caddy 重启失败"
    fi
    [ -z "$FAIL" ] && log "部署完成"
  else
    note_fail "容器重建失败（docker compose up）"
  fi
fi

# ---- 告警状态机：状态存在 .deploy-state 里，跨分钟记忆 ----
PREV=$(cat "$STATE_FILE" 2>/dev/null)
if [ -n "$FAIL" ]; then
  PREV_COUNT=0
  PREV_FAIL=""
  if [ "${PREV:0:4}" = "FAIL" ]; then
    PREV_COUNT=$(echo "$PREV" | cut -d' ' -f2)
    PREV_FAIL=$(echo "$PREV" | cut -d' ' -f3-)
  fi
  if [ "$PREV_FAIL" = "$FAIL" ]; then
    COUNT=$((PREV_COUNT + 1))
  else
    COUNT=1
  fi
  echo "FAIL $COUNT $FAIL" > "$STATE_FILE"
  if [ "$COUNT" -eq 5 ]; then
    alert "🔴 自动部署失败" "失败环节：$FAIL

时间：$(date '+%F %T')
详情见服务器 deploy.log（部署日志）。"
  fi
else
  if [ "${PREV:0:4}" = "FAIL" ]; then
    PREV_COUNT=$(echo "$PREV" | cut -d' ' -f2)
    if [ "${PREV_COUNT:-0}" -ge 5 ]; then
      alert "🟢 自动部署已恢复" "之前失败的自动部署已经恢复正常。

时间：$(date '+%F %T')"
    fi
  fi
  echo "OK" > "$STATE_FILE"
fi
