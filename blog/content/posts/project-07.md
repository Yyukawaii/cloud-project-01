---
title: "项目 07 复盘：Dockerfile 自建镜像（2026-12-04）"
date: 2026-12-04
---

## 这到底有什么用（大白话版）

- **前面六个项目，你一直在"点外卖"**：用别人做好的镜像（nginx、NextChat），网页文件从外面递进去（数据卷外挂）。方便，但你没亲手做过一道菜。这次轮到你写菜谱了
- **Dockerfile 就是菜谱**：写清打底用什么（FROM nginx）、主料怎么放（COPY 网页）、做好了叫什么名字。`docker build` 就是照谱下厨，成品叫镜像
- **分层像千层饼**：你做的饼 28.8MB，翻开 history 一看，真正属于你的只有最上面薄薄三层（网页就 24.6kB），底下全是 nginx 团队早就烙好的。站在别人肩膀上做东西，就是这个意思
- **外挂 vs 自建，怎么选**：外挂像现炒，改口味立刻上桌，适合自己试菜（开发调试）；自建像预制菜，封好包装、印上批次，走到哪家店热出来都是一个味，适合正式卖（交付上线）。没有谁更好，看场合
- **一条保命的分工**：能进包装的只有"菜"（程序和不变的内容）；会变的东西——数据库、证书、监控记录——是店里的流水账本，归数据卷管；密钥更不能印在包装盒上，镜像是要出门送人的，印上去等于把家门钥匙贴在快递箱外面
- **本地和服务器上镜像 ID 不一样别慌**：同一份菜谱，两个厨房各炒一盘，摆盘略有差别很正常。你传的是菜谱（Dockerfile 进 Git），不是那盘菜本身
- **这一课真正练的是**：把成品做成自包含、能复制、带版本号的交付能力——Docker 技能树的最后一块拼图

## 做了什么
- 写了人生第一个 Dockerfile：`FROM nginx:alpine` 打底、`COPY html/ /usr/share/nginx/html/` 把网页烤进镜像、`LABEL` 署名、`EXPOSE 80`
- 本地 `docker build -t ysk-nav:1.0 .` 构建成功（镜像名自己改的，加了姓名缩写 ysk），`docker run -p 8081:80` 试运行，页面正常，镜像独立自带网页
- Compose 的 my-site 从 `image: nginx:alpine + 数据卷` 改为 `build: .` + `image: ysk-nav:1.0`；deploy.sh 的 `docker compose up -d` 加上 `--build`
- 线上验收：push 项目 07 的网页条目后，服务器自动重新构建镜像，新行出现在 yangshengkai.com——新流水线打通

## 关键证据（docker history）
- `docker history ysk-nav:1.0`：最上面三层是自己加的（EXPOSE 0B、COPY 24.6kB、LABEL 0B，都是“几秒前”），下面全是 nginx 官方 10 天前、4 周前的层
- 结论：造镜像 = 在别人的层上叠自己的层；28.8MB 的镜像里，自己的网页只占 24.6kB
- 构建日志 `transferring context: 1.93kB`：.dockerignore 把 .git 挡在构建上下文外，只送了图纸和网页

## 核心概念：外挂（数据卷） vs 自建镜像
- 外挂 = 运行时借文件：改文件立即生效，适合开发调试；但容器依赖宿主机文件，搬家容易开天窗
- 自建 = 构建时打包：改动要重新 build，但成品自包含、环境一致、带版本号可回滚，适合正式交付
- 分工原则（最重要）：**镜像装程序和不变的内容，数据卷装会变的数据和密钥**
  - 密钥绝不能进镜像：镜像会分享、会上仓库，.env 烤进去 = 密钥印在包装盒上
  - 运行时数据（监控记录、证书、数据库）天生属于数据卷
  - 自己的服务器四个容器全是这个分工：成品镜像 + 外挂配置/数据

## 踩的坑
- 第一次 build 报 `failed to connect to the docker API... daemon is running`：Docker Desktop 没启动。docker 命令只是遥控器，引擎（daemon）没开就没人干活——先开 Docker Desktop 等 Engine running
- 本地和服务器上 ysk-nav:1.0 的镜像 ID 不同：正常。同图纸、不同厨房各自构建；传的是“做法”（Dockerfile 进 git），不是成品本身

## 顺手做的保洁
- 删掉服务器上被淘汰的 uptime-kuma:1 镜像，释放 724MB

## 概念链接
- Dockerfile 指令：FROM COPY LABEL EXPOSE
- 镜像分层与构建缓存
- 构建上下文与 .dockerignore
- 镜像 vs 数据卷：内容分工原则
- CI/CD 与自动部署

## 成果
- Docker 技能树补齐最后一块：拉镜像、用镜像、编排容器、数据卷、造镜像，全通
- 和学校《容器云技术与应用》课的 Dockerfile 章节完全对齐，课上的 myubuntu 练习是同一套动作
