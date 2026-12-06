---
title: "项目 09 复盘：私有镜像仓库（2026-12-05）"
date: 2026-12-05
---

## 这到底有什么用（大白话版）

- **先说项目 07 留下的别扭**：菜谱（Dockerfile）传到哪台机器，就在哪台机器现炒一盘。听起来没问题，可两台机器炒出来的 ID 都不一样——你没法保证服务器上跑的，和你本地验过的，是同一盘菜
- **仓库就是你的中央厨房 + 配送中心**：菜在本地做好、封箱、贴批次号，送进仓库存着；服务器要用，直接领成品，不自己炒。三方对账 ID 一字不差，就是"领到的就是验过的"那份安心
- **为什么要"私有"还要上锁**：这是你的仓库，门牌挂在公网（registry.yangshengkai.com），路过的人天天来拧门把手——日志里那个扫描器就是证据。htpasswd 密码锁 + HTTPS，就是仓库的防盗门和监控，不设防等于把菜摆在大街上
- **发版只传变化的层，像补寄快递**：1.1 版十几层里只有 2 层是新的，其余仓库已经有了，直接跳过。网络中途断了也不怕，重推只补缺的那几层，不用从头再来
- **版本号是批次纪律**：内容一变就升号（1.0 → 1.1），旧版原样留着。新版上线发现不对劲，改个号码就能退回旧版——这叫有后悔药的发版
- **这一课真正练的是**：正经发版的版本管理和分发能力。个人玩家是"能跑就行"，工程师是"哪一版、在哪、能不能退"，全说得清

## 做了什么
- 在 cloud-server-01 上搭了自己的私有镜像仓库：官方 `registry:2` 容器（`my-registry`），地址 https://registry.yangshengkai.com ，经 Caddy 反向代理走 HTTPS
- 认证：htpasswd（用户名 sk，密码 bcrypt 哈希存服务器 `registry-auth/htpasswd`，该文件夹已进 .gitignore，和 .env 一个待遇）；镜像数据存 `registry_data` 数据卷
- 把导航站的镜像全流程改道仓库：本地 build → push 到自家仓库 → 服务器 pull → Compose 引用仓库镜像

## 关键证据：三方对账
- 本地 build 的 ysk-nav:1.0，ID `fbd05bd3c491`；push 后仓库回执 digest `sha256:fbd05bd3c4913…`；服务器 pull 下来的镜像 ID 还是 `fbd05bd3c491`——三方一致
- 对照组：服务器自己 build 的 ysk-nav，ID 每次部署都在变（0cf81… → 7b782…）。结论：**按图纸（Dockerfile）各造一遍，每台都不一样；从仓库发成品，每台都一样**

## 第一次正经发版（毕业考试）
发布 ysk-nav:1.1 的完整链路，独立走通：
改网页 → 根目录 `docker build -t registry.yangshengkai.com/ysk-nav:1.1 .` → `docker push` → Compose 里版本号 1.0 改 1.1 → `git push` → 自动部署在服务器 pull 新镜像上线
- 1.1 的 push 十几层里只有 2 层真传，其余 `Layer already exists`——发版只传变化的层
- 版本纪律：内容一变，版本号必升（1.0 → 1.1），不覆盖旧标签，这样随时能退回旧版

## 踩坑实录
1. **在 html 子目录里 build**：`docker build .` 的 `.` 指当前目录，Dockerfile 在项目根目录，子目录里没有图纸直接报错；连锁反应是后面的 push 报 tag 不存在。规则：**docker build 和 git，都在仓库根目录操作**
2. **在子目录里 `git add .`**：只收当前目录以下的改动，根目录的 docker-compose.yml 没进提交，服务器自然切不了版本
3. **push 两次中断**：1.0 时一层的回执超时（timeout awaiting response headers），1.1 时连接 EOF。服务器侧查证：registry 容器一直 Up、日志正常，请求根本没到达——是跨境网络抖动。解法都是直接重推：**分层续传**只补缺层，不重头再来
4. 意外见闻：registry 日志里有自动扫描器（TLM-Audit-Scanner）在试探 /.env、settings.py 等路径，全吃 404。公网服务器天天有人拧门把手，认证和 HTTPS 不是摆设

## 概念链接
- 镜像仓库与镜像分发
- 镜像分层与构建缓存
- 发版流程：构建-推送-拉取
- 版本标签与回滚
- 服务认证：htpasswd 与 bcrypt
- 排障方法：先看日志最后一行

## 下一步可以长出来的
- RAG 镜像（ysk-rag）目前还在服务器本地 build，也可以改成走仓库分发
- 仓库里的镜像数据已在 registry_data 卷中，但每周备份目前只备了项目文件夹和 caddy_data，registry_data 尚未纳入备份
