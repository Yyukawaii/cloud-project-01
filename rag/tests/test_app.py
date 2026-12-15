# 项目 59：问答站接口与逻辑测试
# 假向量模型 + 假 DeepSeek，不装 fastembed、不联网，CI 里秒跑。
import os
import sys

import numpy as np
import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import app as rag  # noqa: E402

LONG = "这是一段足够长的正文内容，用来通过三十个字符的最低长度门槛，继续凑字数凑到够长为止啊。"


# ---------- 切块 ----------

def test_chunk_splits_by_heading():
    text = f"# 标题一\n{LONG}\n## 标题二\n{LONG}第二段。"
    chunks = rag.chunk_text(text, "笔记.md")
    assert len(chunks) == 2
    assert chunks[0]["heading"] == "标题一"
    assert chunks[1]["heading"] == "标题二"
    assert all(c["source"] == "笔记.md" for c in chunks)


def test_chunk_drops_short_pieces():
    text = f"# 标题\n太短了\n## 正文\n{LONG}"
    chunks = rag.chunk_text(text, "笔记.md")
    assert len(chunks) == 1
    assert chunks[0]["heading"] == "正文"


def test_chunk_splits_long_section():
    text = "# 长章节\n" + "\n".join("长" * 100 for _ in range(12))
    chunks = rag.chunk_text(text, "笔记.md")
    assert len(chunks) >= 2
    assert all(c["heading"] == "长章节" for c in chunks)


# ---------- 增量索引 ----------

@pytest.fixture
def index_env(tmp_path, monkeypatch):
    notes = tmp_path / "notes"
    notes.mkdir()
    monkeypatch.setattr(rag, "NOTES_DIR", str(notes))
    monkeypatch.setattr(rag, "INDEX_NPZ", str(tmp_path / "vectors.npz"))
    monkeypatch.setattr(rag, "INDEX_JSON", str(tmp_path / "index.json"))
    calls = {"texts": 0}

    def fake_embed(texts):
        calls["texts"] += len(texts)
        # 每段给一个确定性的假向量，内容不同向量不同
        return np.array([[float(len(t) % 7 + 1), 1.0, 0.0] for t in texts], dtype=np.float32)

    monkeypatch.setattr(rag, "embed_texts", fake_embed)
    return notes, calls


def test_index_reuses_unchanged_notes(index_env):
    notes, calls = index_env
    (notes / "项目01复盘.md").write_text(f"# 一\n{LONG}", encoding="utf-8")
    (notes / "项目02复盘.md").write_text(f"# 二\n{LONG}", encoding="utf-8")
    rag.build_index()
    assert len(rag.state["chunks"]) == 2
    first_calls = calls["texts"]
    assert first_calls == 2
    rag.build_index()  # 没改任何笔记，第二次应全部复用、零向量化
    assert calls["texts"] == first_calls
    assert len(rag.state["chunks"]) == 2


def test_index_only_redoes_changed_note(index_env):
    notes, calls = index_env
    (notes / "项目01复盘.md").write_text(f"# 一\n{LONG}", encoding="utf-8")
    (notes / "项目02复盘.md").write_text(f"# 二\n{LONG}", encoding="utf-8")
    rag.build_index()
    before = calls["texts"]
    (notes / "项目02复盘.md").write_text(f"# 二改\n{LONG}改过了。", encoding="utf-8")
    rag.build_index()
    assert calls["texts"] - before == 1  # 只重算改过的那一篇


def test_index_drops_deleted_note(index_env):
    notes, calls = index_env
    (notes / "项目01复盘.md").write_text(f"# 一\n{LONG}", encoding="utf-8")
    (notes / "项目02复盘.md").write_text(f"# 二\n{LONG}", encoding="utf-8")
    rag.build_index()
    os.remove(notes / "项目02复盘.md")
    rag.build_index()
    assert len(rag.state["chunks"]) == 1
    assert rag.state["chunks"][0]["source"] == "项目01复盘.md"


# ---------- 问答接口 ----------

class FakeDeepSeek:
    """假 DeepSeek：把收到的提示词存下来，返回固定回答"""
    last_prompt = ""

    def __init__(self, *a, **kw):
        pass

    async def __aenter__(self):
        return self

    async def __aexit__(self, *a):
        return False

    async def post(self, url, headers=None, json=None):
        FakeDeepSeek.last_prompt = json["messages"][0]["content"]

        class Resp:
            def json(self):
                return {"choices": [{"message": {"content": "假回答"}}]}
        return Resp()


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(rag, "ACCESS_CODE", "test-code")
    monkeypatch.setattr(rag.httpx, "AsyncClient", FakeDeepSeek)
    rag.state["chunks"] = [
        {"source": "项目05复盘.md", "heading": "自动部署", "text": "deploy.sh 每分钟拉取。"},
        {"source": "项目05复盘.md", "heading": "踩坑", "text": "第一次部署的坑。"},
        {"source": "项目09复盘.md", "heading": "镜像仓库", "text": "registry 的内容。"},
    ]
    rag.state["vectors"] = np.array([[1, 0], [0, 1], [0.7, 0.7]], dtype=np.float32)
    return TestClient(rag.app)


def test_chat_wrong_code_rejected(client):
    r = client.post("/api/chat", json={"code": "wrong", "question": "项目 05 怎么部署"})
    assert r.json() == {"error": "访问密码不对"}


def test_chat_doc_first_locks_to_named_project(client):
    r = client.post("/api/chat", json={"code": "test-code", "question": "项目 05 的自动部署是怎么实现的？"})
    data = r.json()
    assert data["answer"] == "假回答"
    assert len(data["sources"]) == 2
    assert all(s.startswith("项目05复盘.md") for s in data["sources"])
    assert "registry 的内容" not in FakeDeepSeek.last_prompt


def test_chat_vector_search_when_no_project_named(client, monkeypatch):
    class FakeModel:
        def embed(self, texts):
            return iter([np.array([1.0, 0.0], dtype=np.float32)])
    monkeypatch.setattr(rag, "get_model", lambda: FakeModel())
    r = client.post("/api/chat", json={"code": "test-code", "question": "自动部署是怎么回事？"})
    data = r.json()
    assert data["sources"][0] == "项目05复盘.md · 自动部署"  # 向量最接近的排第一


def test_health_reports_chunk_count(client):
    r = client.get("/health")
    assert r.json() == {"status": "ok", "chunks": 3}
