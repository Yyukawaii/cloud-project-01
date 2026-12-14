# 项目 57：留言板接口测试
# 用假的 MySQL 连接和假的 Redis 顶替真服务，CI 里不用起数据库也能跑。
# 测的是接口行为：参数校验、缓存命中/未命中、写后删缓存、Redis 挂了降级。
import json
import os
import sys
from datetime import datetime
from unittest.mock import MagicMock, patch

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import redis as redis_lib
from fastapi.testclient import TestClient

import app as guestbook

client = TestClient(guestbook.app)


def fake_conn(rows=None):
    """造一个假的 MySQL 连接，fetchall 返回预设的行。"""
    conn = MagicMock()
    cur = conn.cursor.return_value.__enter__.return_value
    cur.fetchall.return_value = rows or []
    return conn


def fake_redis(cached=None):
    r = MagicMock()
    r.get.return_value = cached
    return r


def test_index_page():
    res = client.get("/")
    assert res.status_code == 200
    assert "留言板" in res.text


def test_post_message_ok_and_cache_deleted():
    conn = fake_conn()
    r = fake_redis()
    with patch.object(guestbook, "get_conn", return_value=conn), patch.object(
        guestbook, "get_redis", return_value=r
    ):
        res = client.post("/api/messages", json={"name": "sk", "content": "你好"})
    assert res.status_code == 200
    assert res.json() == {"ok": True}
    # 写库用了参数化 SQL，数据作为参数传，不是拼进字符串
    sql, params = conn.cursor.return_value.__enter__.return_value.execute.call_args[0]
    assert "%s" in sql
    assert params == ("sk", "你好")
    # 写完删缓存，下一次读才能拿到新数据
    r.delete.assert_called_once_with(guestbook.CACHE_KEY)


def test_post_blank_name_rejected():
    res = client.post("/api/messages", json={"name": "   ", "content": "你好"})
    assert res.status_code == 400


def test_post_name_too_long_rejected():
    res = client.post("/api/messages", json={"name": "x" * 21, "content": "你好"})
    assert res.status_code == 422


def test_post_content_too_long_rejected():
    res = client.post("/api/messages", json={"name": "sk", "content": "x" * 501})
    assert res.status_code == 422


def test_list_cache_hit_skips_db():
    cached = json.dumps([{"id": 1, "name": "sk", "content": "缓存里的", "created_at": "2026-12-14 17:00"}])
    with patch.object(guestbook, "get_redis", return_value=fake_redis(cached)), patch.object(
        guestbook, "get_conn"
    ) as mock_conn:
        res = client.get("/api/messages")
    assert res.status_code == 200
    assert res.headers["X-Cache"] == "HIT"
    assert res.json()[0]["content"] == "缓存里的"
    mock_conn.assert_not_called()


def test_list_cache_miss_reads_db_and_backfills():
    rows = [{"id": 2, "name": "sk", "content": "数据库里的", "created_at": datetime(2026, 12, 14, 17, 0)}]
    r = fake_redis(cached=None)
    with patch.object(guestbook, "get_redis", return_value=r), patch.object(
        guestbook, "get_conn", return_value=fake_conn(rows)
    ):
        res = client.get("/api/messages")
    assert res.status_code == 200
    assert res.headers["X-Cache"] == "MISS"
    assert res.headers["X-DB"] == "replica"
    assert res.json()[0]["created_at"] == "2026-12-14 17:00"
    r.setex.assert_called_once()


def test_list_redis_down_falls_back_to_db():
    rows = [{"id": 3, "name": "sk", "content": "降级读到的", "created_at": datetime(2026, 12, 14, 17, 0)}]
    r = MagicMock()
    r.get.side_effect = redis_lib.RedisError("redis down")
    r.setex.side_effect = redis_lib.RedisError("redis down")
    with patch.object(guestbook, "get_redis", return_value=r), patch.object(
        guestbook, "get_conn", return_value=fake_conn(rows)
    ):
        res = client.get("/api/messages")
    assert res.status_code == 200
    assert res.json()[0]["content"] == "降级读到的"
