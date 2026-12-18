#!/usr/bin/env python3
"""AI 服务器日报: Prometheus 数据 -> DeepSeek 总结 -> ServerChan 微信"""
import json, os, sys, urllib.error, urllib.parse, urllib.request
from datetime import datetime

BASE = os.path.dirname(os.path.abspath(__file__))
PROM = "http://127.0.0.1:9090"

def load_env():
    env = {}
    try:
        with open(os.path.join(BASE, ".env"), encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    k, v = line.split("=", 1)
                    env[k.strip()] = v.strip().strip('"').strip("'")
    except FileNotFoundError:
        pass
    return env

def prom_query(expr):
    url = PROM + "/api/v1/query?query=" + urllib.parse.quote(expr)
    with urllib.request.urlopen(url, timeout=15) as r:
        data = json.load(r)
    result = data["data"]["result"]
    if not result:
        return None
    return float(result[0]["value"][1])

MEM = "100*(1-node_memory_MemAvailable_bytes/node_memory_MemTotal_bytes)"
CPU = '100-avg(rate(node_cpu_seconds_total{mode="idle"}[5m]))*100'
DISK = '100*(1-node_filesystem_avail_bytes{mountpoint="/",fstype!="rootfs"}/node_filesystem_size_bytes{mountpoint="/",fstype!="rootfs"})'
SWAP = "100*(1-node_memory_SwapFree_bytes/node_memory_SwapTotal_bytes)"

def collect():
    m = {}
    m["mem_now"] = prom_query(MEM)
    m["mem_max24"] = prom_query(f"max_over_time(({MEM})[24h:5m])")
    m["cpu_now"] = prom_query(CPU)
    m["cpu_avg24"] = prom_query(f"avg_over_time(({CPU})[24h:5m])")
    m["cpu_max24"] = prom_query(f"max_over_time(({CPU})[24h:5m])")
    m["disk"] = prom_query(DISK)
    m["swap"] = prom_query(SWAP)
    m["load1"] = prom_query("node_load1")
    up = prom_query("node_time_seconds-node_boot_time_seconds")
    m["uptime_days"] = up / 86400 if up else None
    rx = prom_query('increase(node_network_receive_bytes_total{device="eth0"}[24h])')
    tx = prom_query('increase(node_network_transmit_bytes_total{device="eth0"}[24h])')
    m["rx_mb"] = rx / 1048576 if rx else None
    m["tx_mb"] = tx / 1048576 if tx else None
    m["targets_up"] = prom_query("sum(up)")
    m["targets_all"] = prom_query("count(up)")
    return m

def fmt(v, unit="%", nd=1):
    return "无数据" if v is None else f"{v:.{nd}f}{unit}"

def raw_text(m):
    return (
        f"内存 现在 {fmt(m['mem_now'])}，24h峰值 {fmt(m['mem_max24'])}\n"
        f"CPU 现在 {fmt(m['cpu_now'])}，24h平均 {fmt(m['cpu_avg24'])}，峰值 {fmt(m['cpu_max24'])}\n"
        f"磁盘 {fmt(m['disk'])}，Swap {fmt(m['swap'])}，负载 {fmt(m['load1'],'',2)}\n"
        f"24h流量 入 {fmt(m['rx_mb'],'MB',0)} / 出 {fmt(m['tx_mb'],'MB',0)}\n"
        f"监控目标 {fmt(m['targets_up'],'',0)}/{fmt(m['targets_all'],'',0)} 正常，"
        f"已连续运行 {fmt(m['uptime_days'],'天',1)}"
    )

def ai_summary(env, raw):
    key = env.get("DEEPSEEK_API_KEY") or env.get("OPENAI_API_KEY")
    if not key:
        return None
    body = json.dumps({
        "model": "deepseek-chat",
        "messages": [
            {"role": "system", "content": "你是服务器运维助手。根据监控数据写一段80字以内的中文日报，"
             "先说整体是否健康，再点出最值得注意的一两个数字，用大白话，不要用markdown标题。"},
            {"role": "user", "content": raw},
        ],
        "temperature": 0.5,
    }).encode()
    req = urllib.request.Request(
        "https://api.deepseek.com/chat/completions", data=body,
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {key}"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)["choices"][0]["message"]["content"].strip()

def send_wechat(env, title, desp):
    key = env.get("SERVERCHAN_SENDKEY")
    if not key:
        print("缺 SERVERCHAN_SENDKEY"); return False
    data = urllib.parse.urlencode({"title": title, "desp": desp[:4000]}).encode()
    try:
        with urllib.request.urlopen(f"https://sctapi.ftqq.com/{key}.send", data=data, timeout=30) as r:
            print(r.read().decode()[:300])
    except urllib.error.HTTPError as e:
        print("ServerChan 报错:", e.code, e.read().decode()[:300])
        return False
    return True

def main():
    env = load_env()
    m = collect()
    raw = raw_text(m)
    print(raw)
    try:
        summary = ai_summary(env, raw)
    except Exception as e:
        print("AI 总结失败:", e); summary = None
    date = datetime.now().strftime("%m月%d日")
    desp = (summary + "\n\n---\n" + raw) if summary else raw
    ok = send_wechat(env, f"服务器日报 {date}", desp)
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
