---
title: "项目01 - Docker部署导航站复盘"
date: 2026-12-02
---

日期：2026-12-02
专业：云计算技术应用 · 大二
项目地址（本机）：`D:\AI\muse\project1\cloud-project-01`
成果：http://localhost:8080 打开个人学习导航站，容器 `my-first-site` 状态 Up，`8080->80`

## 这到底有什么用（大白话版）

- **先说这事到底在干嘛**：以前在自己电脑上装软件，装一个乱一个，换台电脑又得重来。Docker 就是把"网站 + 它需要的全部环境"打包进一个标准箱子，箱子搬到哪，打开都一样能跑
- **比方**：镜像像一份冻好的预制菜配方（模板），容器是照着配方热出来的那盘菜（跑起来的实例）；想吃几盘热几盘，配方本身不变
- **端口映射是啥**：容器是关着门的小房间，`8080:80` 就是在墙上开个窗口——外面的人从你电脑的 8080 窗口喊话，里面 80 号的服务员应答
- **数据卷是啥**：网页文件不封死在箱子里，而是从外面递进去的。你在本地改文件，箱子里立刻看到新版，省了每次重新打包——这就是为什么改完页面刷新就生效
- **这时候的网站还只是"在自己房间里搭的小舞台"**：只有你自己的电脑能看（localhost），别人看不见。别小看这一步，后面十几个项目全是站在这个箱子上的
- **这一课真正练的是**：把软件打包成"能搬走、能复现的成品"的意识——这是后面上云、私有仓库、K8s 的共同地基

## 我做了什么

1. 用 winget 安装 Git 和 Docker Desktop
2. 开启 Windows 的 Virtual Machine Platform 和 WSL 功能，重启 Windows
3. 用 Docker Compose 拉起 nginx:alpine，挂载本地 html 目录
4. 改 `html/index.html` 成自己的版本（姓名、部署过的 AI 工具、正在学的内容），保存后 Ctrl+F5 刷新即生效

我部署过的 AI 工具：Muse、Claude、ChatGPT、DeepSeek、Grok、Gemini、WorkBuddy、Kimi

## 知识点（点开链接建子笔记）

- Docker镜像、容器与端口映射
  - 镜像是模板，容器是跑起来的实例；`8080:80` = 本机 8080 端口 → 容器 80 端口
- Docker Compose常用命令
  - `docker compose up -d` 启动、`ps` 看状态、`logs` 看日志、`down` 停掉
  - `docker ps` 能打出表头 = Docker 引擎真在跑
- WSL2踩坑-Virtual Machine Platform
  - Docker Desktop 左下角 Engine stopped、running 几秒又停，多半是这个 Windows 功能没开
  - 管理员 PowerShell：`Enable-WindowsOptionalFeature -Online -FeatureName VirtualMachinePlatform`
  - 改完必须重启整个 Windows，只重启 Docker Desktop 没用

## 这次最有价值的一课

页面改完不用重启容器就生效，因为 Compose 里挂了 volume：
`./html:/usr/share/nginx/html:ro`
本地文件改了，容器里读到的就是新文件。概念看十遍，不如亲手改一次。

## 下一步

- [ ] 把项目传到 Gitee/GitHub，README 和截图一起放好
- [ ] 项目 02：待定（云服务器部署方向）
