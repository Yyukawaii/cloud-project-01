# 项目 08：个人笔记 RAG 问答
# 流程：笔记切块 -> 向量化 -> 提问时检索最相关的片段 -> 交给 DeepSeek 依据片段回答
import hashlib
import json
import os
import re
import glob
import numpy as np
import httpx
from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

NOTES_DIR = "/data/notes"
CACHE_DIR = "/data/cache"
INDEX_NPZ = "/data/vectors.npz"
INDEX_JSON = "/data/index.json"
DEEPSEEK_API_KEY = os.environ.get("DEEPSEEK_API_KEY", "")
ACCESS_CODE = os.environ.get("CODE", "")
TOP_K = 8

app = FastAPI()
state = {"model": None, "chunks": [], "vectors": None}


def chunk_text(text, source):
    """把一篇 markdown 笔记切成小块：先按标题分段，段内再按长度合并"""
    chunks = []
    heading = ""
    buf = ""
    for line in text.splitlines():
        if line.startswith("#"):
            if buf.strip():
                chunks.append({"source": source, "heading": heading, "text": buf.strip()})
                buf = ""
            heading = line.lstrip("# ").strip()
        else:
            buf += line + "\n"
            if len(buf) >= 500:
                chunks.append({"source": source, "heading": heading, "text": buf.strip()})
                buf = ""
    if buf.strip():
        chunks.append({"source": source, "heading": heading, "text": buf.strip()})
    return [c for c in chunks if len(c["text"]) >= 30]


def get_model():
    """向量模型懒加载：只有真要算向量时才请它出场"""
    from fastembed import TextEmbedding
    if state["model"] is None:
        state["model"] = TextEmbedding(model_name="BAAI/bge-small-zh-v1.5", cache_dir=CACHE_DIR)
    return state["model"]


def notes_fingerprint():
    """给全部笔记算一个指纹：文件名+内容一起哈希，改一个字都会变"""
    h = hashlib.sha256()
    for path in sorted(glob.glob(os.path.join(NOTES_DIR, "*.md"))):
        h.update(os.path.basename(path).encode("utf-8"))
        with open(path, "rb") as f:
            h.update(f.read())
    return h.hexdigest()


def build_index():
    """建索引：笔记没变就读盘里的现成向量；变了才重新切块算向量并存盘"""
    fp = notes_fingerprint()
    if os.path.exists(INDEX_NPZ) and os.path.exists(INDEX_JSON):
        try:
            with open(INDEX_JSON, encoding="utf-8") as f:
                saved = json.load(f)
            if saved.get("fingerprint") == fp and saved.get("chunks"):
                state["chunks"] = saved["chunks"]
                state["vectors"] = np.load(INDEX_NPZ)["vectors"]
                print(f"索引从磁盘加载：{len(state['chunks'])} 个片段（笔记没变，跳过向量化）", flush=True)
                return
        except Exception as e:
            print(f"读盘索引失败，改走重建：{e}", flush=True)
    all_chunks = []
    for path in sorted(glob.glob(os.path.join(NOTES_DIR, "*.md"))):
        with open(path, encoding="utf-8") as f:
            all_chunks.extend(chunk_text(f.read(), os.path.basename(path)))
    state["chunks"] = all_chunks
    if all_chunks:
        texts = [c["heading"] + "\n" + c["text"] for c in all_chunks]
        vecs = np.array(list(get_model().embed(texts)), dtype=np.float32)
        vecs /= np.linalg.norm(vecs, axis=1, keepdims=True)
        state["vectors"] = vecs
        np.savez(INDEX_NPZ, vectors=vecs)
        with open(INDEX_JSON, "w", encoding="utf-8") as f:
            json.dump({"fingerprint": fp, "chunks": all_chunks}, f, ensure_ascii=False)
    else:
        state["vectors"] = None
    print(f"索引完成：{len(all_chunks)} 个片段（已存盘）", flush=True)


@app.on_event("startup")
def startup():
    os.makedirs(NOTES_DIR, exist_ok=True)
    os.makedirs(CACHE_DIR, exist_ok=True)
    build_index()


@app.get("/health")
def health():
    return {"status": "ok", "chunks": len(state["chunks"])}


class ChatRequest(BaseModel):
    code: str
    question: str


@app.post("/api/chat")
async def chat(req: ChatRequest):
    if not ACCESS_CODE or req.code != ACCESS_CODE:
        return {"error": "访问密码不对"}
    if state["vectors"] is None:
        return {"error": "笔记还没传上来，或者索引是空的"}
    # 1) 文档优先：问题点名了某个项目，就锁定那篇笔记，整篇片段都带上
    #    （治老毛病：泛问时关键段总排不进 TOP_K。整篇才几段，全给最稳）
    picked = None
    m = re.search(r"项目\s*(\d{1,2})", req.question)
    if m:
        num = int(m.group(1))
        names = (f"项目{num:02d}", f"项目{num}")
        doc_chunks = [c for c in state["chunks"] if any(n in c["source"] for n in names)]
        if doc_chunks:
            picked = doc_chunks
    if picked is None:
        # 没点名项目时，走原来的全局向量检索取 TOP_K 段
        qvec = np.array(list(get_model().embed([req.question]))[0], dtype=np.float32)
        qvec /= np.linalg.norm(qvec)
        scores = state["vectors"] @ qvec
        top_idx = np.argsort(scores)[::-1][:TOP_K]
        picked = [state["chunks"][i] for i in top_idx]
    context = "\n\n".join(
        "【出自 " + c["source"] + " · " + c["heading"] + "】\n" + c["text"] for c in picked
    )
    # 2) 带着片段问 DeepSeek
    prompt = (
        "你是杨胜凯的学习笔记助手。下面是从他的笔记里检索到的相关片段，"
        "请优先依据这些片段回答问题；如果片段里没有答案，就直说笔记里没记，不要编造。"
        "用中文回答，简洁清楚。\n\n" + context
    )
    async with httpx.AsyncClient(timeout=60) as client:
        resp = await client.post(
            "https://api.deepseek.com/chat/completions",
            headers={"Authorization": f"Bearer {DEEPSEEK_API_KEY}"},
            json={
                "model": "deepseek-chat",
                "messages": [
                    {"role": "system", "content": prompt},
                    {"role": "user", "content": req.question},
                ],
            },
        )
    data = resp.json()
    if "choices" not in data:
        return {"error": f"DeepSeek 调用失败：{data}"}
    return {
        "answer": data["choices"][0]["message"]["content"],
        "sources": [f"{c['source']} · {c['heading']}" for c in picked],
    }


PAGE = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>我的笔记问答</title>
<style>
body{font-family:sans-serif;max-width:720px;margin:0 auto;padding:16px;background:#f6f7f9}
h1{font-size:20px}
.card{background:#fff;border-radius:12px;padding:16px;margin-top:12px;box-shadow:0 1px 4px rgba(0,0,0,.06)}
input,textarea{width:100%;box-sizing:border-box;padding:10px;border:1px solid #ddd;border-radius:8px;font-size:15px}
button{margin-top:10px;background:#2563eb;color:#fff;border:0;padding:10px 22px;border-radius:8px;font-size:15px;cursor:pointer}
#answer{white-space:pre-wrap;line-height:1.7}
.src{color:#666;font-size:13px;margin-top:10px;line-height:1.6}
</style>
</head>
<body>
<h1>我的笔记问答</h1>
<div class="card">
<input id="code" type="password" placeholder="访问密码（和 AI 站同一个）">
<textarea id="q" rows="3" placeholder="问问你的笔记，比如：项目 05 的自动部署是怎么实现的？" style="margin-top:10px"></textarea>
<button onclick="ask()">提问</button>
</div>
<div class="card" id="out" style="display:none">
<div id="answer"></div>
<div class="src" id="sources"></div>
</div>
<script>
const codeEl=document.getElementById('code');
codeEl.value=localStorage.getItem('rag_code')||'';
function fmt(t){
  t=t.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
  t=t.replace(/\*\*([^*]+)\*\*/g,'<b>$1</b>');
  t=t.replace(/`([^`]+)`/g,'<code>$1</code>');
  t=t.replace(/^### (.*)$/gm,'<b>$1</b>').replace(/^## (.*)$/gm,'<b>$1</b>');
  t=t.replace(/^- (.*)$/gm,'• $1');
  return t;
}
async function ask(){
  const code=codeEl.value.trim(), question=document.getElementById('q').value.trim();
  if(!code||!question){alert('密码和问题都要填');return}
  localStorage.setItem('rag_code',code);
  const out=document.getElementById('out'), ans=document.getElementById('answer'), src=document.getElementById('sources');
  out.style.display='block'; ans.textContent='思考中……'; src.textContent='';
  const r=await fetch('/api/chat',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({code,question})});
  const d=await r.json();
  if(d.error){ans.textContent='出错了：'+d.error;return}
  ans.innerHTML=fmt(d.answer);
  src.textContent='参考片段：'+d.sources.join('；');
}
</script>
</body>
</html>"""


@app.get("/", response_class=HTMLResponse)
def index():
    return PAGE
