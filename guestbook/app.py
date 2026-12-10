# 项目 10+12+24：MySQL 留言板 + Redis 缓存 + 读写分离
# 写留言、建表走主库；读留言（缓存未命中时）走从库，从库连不上自动回落主库。
# 响应头 X-DB 会标明这次读的是 replica 还是 master，方便验收。
# 读留言走 cache-aside：先查 Redis，命中直接返回；未命中查 MySQL 并回填缓存。
# 写留言后删掉缓存（失效），下一次读会重新查 MySQL 拿到最新数据。
# Redis 挂了也不怕：缓存操作全部容错，自动退回直查 MySQL。
import json
import os
import time

import pymysql
import redis
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse
from pydantic import BaseModel, Field

app = FastAPI(title="ysk-guestbook")

# 双实例负载均衡（项目 38）：每个实例用环境变量标明自己是谁，
# 响应头 X-Instance 会告诉我们这次请求落在了哪个实例上。
INSTANCE_NAME = os.environ.get("INSTANCE_NAME", "guestbook-1")

WRITE_CONFIG = {
    "host": os.environ.get("MYSQL_HOST", "mysql"),
    "port": 3306,
    "user": os.environ.get("MYSQL_USER", "guestbook"),
    "password": os.environ.get("MYSQL_PASSWORD", ""),
    "database": os.environ.get("MYSQL_DATABASE", "guestbook"),
    "charset": "utf8mb4",
    "cursorclass": pymysql.cursors.DictCursor,
    "connect_timeout": 5,
}

# 读库配置：和写库只差 host，指向从库
READ_CONFIG = dict(WRITE_CONFIG, host=os.environ.get("MYSQL_READ_HOST", "mysql-replica"))

CACHE_KEY = "guestbook:messages"
CACHE_TTL = 60  # 缓存活 60 秒，过期自动失效


def get_redis():
    return redis.Redis(
        host=os.environ.get("REDIS_HOST", "redis"),
        port=6379,
        password=os.environ.get("REDIS_PASSWORD") or None,
        decode_responses=True,
        socket_connect_timeout=2,
        socket_timeout=2,
    )


def get_conn(config=WRITE_CONFIG, retries=10):
    # MySQL 容器刚启动时要等几秒才接受连接，失败就重试
    last_err = None
    for _ in range(retries):
        try:
            return pymysql.connect(**config)
        except pymysql.MySQLError as err:
            last_err = err
            time.sleep(2)
    raise last_err


def init_db():
    conn = get_conn()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS messages (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    name VARCHAR(20) NOT NULL,
                    content VARCHAR(500) NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
                """
            )
        conn.commit()
    finally:
        conn.close()


@app.on_event("startup")
def on_startup():
    init_db()


class MessageIn(BaseModel):
    name: str = Field(min_length=1, max_length=20)
    content: str = Field(min_length=1, max_length=500)


@app.get("/api/messages")
def list_messages():
    # 第一步：查缓存
    try:
        cached = get_redis().get(CACHE_KEY)
    except redis.RedisError:
        cached = None  # Redis 不可用就当没缓存，继续往下走
    if cached is not None:
        return JSONResponse(
            content=json.loads(cached), headers={"X-Cache": "HIT", "X-Instance": INSTANCE_NAME}
        )
    # 第二步：缓存未命中，查 MySQL——优先从库，从库不行回落主库
    try:
        conn = get_conn(READ_CONFIG, retries=1)
        db_used = "replica"
    except pymysql.MySQLError:
        conn = get_conn(WRITE_CONFIG, retries=1)
        db_used = "master"
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT id, name, content, created_at FROM messages "
                "ORDER BY id DESC LIMIT 100"
            )
            rows = cur.fetchall()
    finally:
        conn.close()
    for row in rows:
        row["created_at"] = row["created_at"].strftime("%Y-%m-%d %H:%M")
    # 第三步：回填缓存，60 秒内再有人读就直接命中
    try:
        get_redis().setex(CACHE_KEY, CACHE_TTL, json.dumps(rows, ensure_ascii=False))
    except redis.RedisError:
        pass
    return JSONResponse(content=rows, headers={"X-Cache": "MISS", "X-DB": db_used, "X-Instance": INSTANCE_NAME})


@app.post("/api/messages")
def add_message(msg: MessageIn):
    name = msg.name.strip()
    content = msg.content.strip()
    if not name or not content:
        raise HTTPException(status_code=400, detail="名字和留言都不能为空")
    conn = get_conn(retries=1)
    try:
        with conn.cursor() as cur:
            # 参数化 SQL：%s 是占位符，数据和命令分开走，防注入
            cur.execute(
                "INSERT INTO messages (name, content) VALUES (%s, %s)",
                (name, content),
            )
        conn.commit()
    finally:
        conn.close()
    # 数据变了，旧缓存作废：删掉它，下一次读自动重查 MySQL
    try:
        get_redis().delete(CACHE_KEY)
    except redis.RedisError:
        pass
    return {"ok": True}


PAGE = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>sk 的留言板</title>
<style>
  body { font-family: sans-serif; max-width: 640px; margin: 40px auto; padding: 0 16px; }
  input, textarea { width: 100%; padding: 8px; margin: 6px 0; box-sizing: border-box; }
  button { padding: 8px 20px; cursor: pointer; }
  .msg { border-bottom: 1px solid #ddd; padding: 10px 0; }
  .meta { color: #888; font-size: 13px; }
</style>
</head>
<body>
<h1>留言板</h1>
<p>这是 sk 的第一个带数据库的网站：写留言走主库，读留言走 Redis 缓存和 MySQL 从库。</p>
<input id="name" maxlength="20" placeholder="你的名字">
<textarea id="content" maxlength="500" rows="3" placeholder="写点什么"></textarea>
<button id="send">留言</button>
<div id="list"></div>
<script>
async function load() {
  const res = await fetch('/api/messages');
  const rows = await res.json();
  const list = document.getElementById('list');
  list.textContent = '';
  for (const row of rows) {
    const div = document.createElement('div');
    div.className = 'msg';
    const meta = document.createElement('div');
    meta.className = 'meta';
    // textContent 只当文字显示，留言里写 <script> 也不会执行，防 XSS
    meta.textContent = row.name + ' · ' + row.created_at;
    const body = document.createElement('div');
    body.textContent = row.content;
    div.appendChild(meta);
    div.appendChild(body);
    list.appendChild(div);
  }
}
document.getElementById('send').onclick = async () => {
  const name = document.getElementById('name').value.trim();
  const content = document.getElementById('content').value.trim();
  if (!name || !content) { alert('名字和留言都不能为空'); return; }
  const res = await fetch('/api/messages', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ name, content })
  });
  if (res.ok) {
    document.getElementById('content').value = '';
    load();
  } else {
    alert('留言失败，稍后再试');
  }
};
load();
</script>
</body>
</html>
"""


@app.get("/", response_class=HTMLResponse)
def index():
    return PAGE
