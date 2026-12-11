# 杨胜凯的云计算学习项目


## 项目 01：用 Docker 部署个人学习导航站

深圳职业技术大学 · 云计算技术应用 · 大二 · ysk
完成时间：2026-12-02

**成果**

* 浏览器打开 http://localhost:8080，能看到“你好，我是 sk”
* `docker compose ps` 显示 `my-first-site` 状态 Up，`8080->80`
* 镜像：`nginx:alpine`，容器名：`my-first-site`

**环境**

* Windows + PowerShell 5.1
* Docker 29.10.1、Docker Compose v5.8.1、Git 2.56.1
* 项目位置（用户电脑）：`D:\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\AI\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\muse\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\project1\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\cloud-project-01`

**怎么运行**

```powershell
cd "D:\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\AI\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\muse\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\project1\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\cloud-project-01"
docker compose up -d
docker compose ps
# 浏览器打开 http://localhost:8080
docker compose logs
docker compose down
```

**我学到的**

* Docker 镜像 / 容器 / 端口映射（8080:80）是什么
* volumes 挂载：`./html:/usr/share/nginx/html:ro`，改本地 html 保存后，浏览器 Ctrl+F5 刷新就能看到变化，不用重启容器
* `docker compose up -d / ps / logs / down` 的用法

**遇到的问题和解决办法**

1. **终端说找不到 docker / git**：电脑上还没装。管理员 PowerShell 用 winget 装 `Git.Git` 和 `Docker.DockerDesktop`，Docker 选 WSL 2 后端；装完关掉旧终端重开一个再跑版本命令。
2. **Docker Desktop 左下角 Engine stopped，running 几秒又停**：原因是 Windows 的 Virtual Machine Platform 功能没开。管理员 PowerShell 跑 `Enable-WindowsOptionalFeature -Online -FeatureName VirtualMachinePlatform`，顺手再开 `Microsoft-Windows-Subsystem-Linux`，然后重启整个 Windows（只重启 Docker Desktop 没用）。
3. **8080 端口被占（备用）**：把 `docker-compose.yml` 里的 `"8080:80"` 改成 `"8081:80"`，先 `docker compose down` 再 `up -d`，打开 http://localhost:8081。


**截图**

![导航站效果图](screenshot.png)



## 项目 02：部署上云（2026-12-03）

- 服务器：腾讯云轻量，中国香港，2核2G，Ubuntu 22.04

- 公网地址：http://43.155.26.57:8080



## 项目 03：绑定域名 + HTTPS（2026-12-03）

- 域名：yangshengkai.com（腾讯云注册，88 元/年）
- 解析：DNS A 记录（@ 和 www）指向 43.155.26.57
- HTTPS：Caddy 反向代理到 nginx 容器，Let's Encrypt 证书自动签发和续期
- 成果：https://yangshengkai.com 已上线，地址栏带锁



## 项目 04：部署 AI 聊天站（2026-12-04）
- 应用：NextChat（Docker 容器）+ DeepSeek API
- 地址：https://ai.yangshengkai.com
- 部署：子域名 A 记录指向服务器，Caddy 反向代理到 NextChat 容器（内网 3000 端口），证书自动签发
- 密钥管理：API Key 和访问密码只存服务器的 .env 文件，.gitignore 忽略，绝不进 Git 仓库



## 项目 05：自动部署（2026-12-04）
- 机制：服务器 cron 每分钟运行 deploy.sh，发现 Gitee 有新提交就自动 git pull + docker compose up -d + 重启 Caddy
- 日志：deploy.log 记录每次部署的时间和提交号，出问题先看它
- 前置：ubuntu 已加入 docker 用户组，脚本能无人值守地运行 docker
- 效果：本地 push 后约 1 分钟网站自动更新，不再登录服务器手动 pull



## 项目 06：监控与备份（2026-12-04）
- 监控：Uptime Kuma v2，https://status.yangshengkai.com，每分钟检测导航站和 AI 聊天站，面板显示可用率、响应时间和证书有效期
- 部署：status 子域名 A 记录 + Caddy 反向代理到监控容器（内网 3001 端口），数据存 kuma_data 数据卷
- 备份：backup.sh 由 cron 每周日凌晨 3 点自动运行，把项目文件（含服务器独有的 .env）和 Caddy 证书数据卷打包到 ~/backups，只保留最近 28 天
- 边界：备份与服务器同机，只防误删误改；防服务器本身出事需要异地副本（待办）



## 项目 07：Dockerfile 自建镜像（2026-12-04）
- 写 Dockerfile：FROM nginx:alpine + COPY 把网页烤进镜像，配 .dockerignore 排除 .git，打出自己的镜像 ysk-nav:1.0
- Compose 的导航站改为 build 构建：从“官方镜像 + 数据卷外挂网页”升级为“跑自建镜像”；deploy.sh 加 --build，push 后服务器自动重新构建镜像
- 分工原则：镜像装程序和不变的内容，数据卷装会变的数据和密钥（.env、Caddyfile 仍然外挂）



## 项目 08：RAG 笔记问答（2026-12-04）
- 地址：https://ask.yangshengkai.com，访问密码与 AI 站共用
- 原理：笔记切块（当前 34 个片段）→ 本地模型 bge-small-zh 向量化 → 提问时用余弦相似度检索最相关的 4 段 → 交给 DeepSeek 依据片段回答并列出出处；笔记里没记的会直说没记，不编造
- 实现：手写的 FastAPI 程序（rag/app.py），自建镜像 ysk-rag:1.0；笔记数据只放服务器 rag-data/ 文件夹（不进仓库），加新笔记后重启 rag 容器即可重建索引
- 语料：项目 01~07 复盘笔记，课程笔记可后续加入



## 项目 09：私有镜像仓库（2026-12-05）
- 地址：https://registry.yangshengkai.com，官方 registry:2 容器，htpasswd 账号密码认证，镜像数据存 registry_data 卷；密码文件在服务器 registry-auth/（已 gitignore）
- 打通镜像分发：本地 build 的 ysk-nav 推入仓库后，服务器 pull 下来的镜像 ID（fbd05bd3c491）与本地、仓库 digest 三方一致——从此"一处构建，处处同一镜像"
- 导航站已改用仓库镜像并完成第一次正经发版：ysk-nav:1.1（改网页 → 本地 build → push 仓库 → Compose 改版本号 → git push 自动部署拉新版）
- 踩坑：build 要在根目录（Dockerfile 所在层）；git add . 只收当前目录以下；push 遇超时/EOF 直接重推，分层续传只补缺层



## 项目 10：MySQL 留言板（2026-12-05）
- 地址：https://guestbook.yangshengkai.com，第一个带数据库的网站
- 架构：MySQL 8 容器（my-mysql，数据存 mysql_data 卷，3306 只走内网绝不对外）+ 自写 FastAPI 后端（ysk-guestbook:1.0），健康检查保证后端等数据库就绪才启动
- 安全：应用用最小权限账号（只碰 guestbook 库），密码在服务器 .env；SQL 参数化防注入，前端 textContent 防 XSS
- 备份扩充：每周备份新增 registry_data、kuma_data 数据卷和 mysqldump 导出的留言数据库
- 踩坑：粘贴带缩进的 Compose 配置进行首空格丢失，整段错位；解法是整文件覆盖已验证的配置，不手工拼



## 项目 11：真·CI/CD（2026-12-06）

- 代码双推：origin=Gitee（服务器部署脚本盯），github=GitHub（Actions 盯）
- GitHub Actions（.github/workflows/build-nav.yml）：push 改动 html/ 或 Dockerfile 时自动构建 ysk-nav 镜像，推到私有仓库，标签 latest + 提交哈希
- 仓库密码存 GitHub Secrets，不进代码
- 服务器 deploy.sh 每分钟拉取 latest 镜像，有新版自动换容器
- 效果：改代码 → push → 约两分钟后网站自动更新，全程不碰 Docker 和服务器



## 项目 12：Redis 缓存（2026-12-06）

- 新增 my-redis 容器（redis:7-alpine，内网专用、带密码、128MB 上限 + LRU 淘汰）
- 留言板读接口走 cache-aside：先查 Redis，未命中查 MySQL 并回填（TTL 60 秒）；写留言后删缓存失效
- Redis 不可用时自动退回直查 MySQL，响应头 X-Cache 标记数据来源



## 项目 13：Kubernetes 入门（2026-12-06）

- 本地用 kind 起单节点集群（v1.37.0），kind load 把 ysk-nav:1.0 递进集群
- k8s/nav.yaml：Deployment（2 副本）+ Service，kubectl apply 部署
- 验证自愈：手动删 Pod，8 秒自动补位；验证扩缩容：scale 到 4 副本
- port-forward 访问页面；集群在本地，不影响云上系统



## 项目 14：K8s 多节点（2026-12-06）

- kind 三节点集群 ysk3（1 control-plane + 2 worker），导航站副本跨节点分布
- drain 演练：排空 worker2，其 Pod 自动在 worker 上补位；uncordon 恢复
- 理解调度、污点、DaemonSet 与节点容错期



## 项目 15：公开博客站（2026-12-06）

- Hugo 静态博客上线 blog.yangshengkai.com，14 篇项目复盘即全部文章
- 多阶段构建 ysk-blog:1.0（Hugo 生成 + nginx 托管），第 10 个容器
- 附带实录：上线时构建把 2G 内存压爆导致全站失联，控制台定位内存耗尽后重启恢复；事后补 2G swap 防复发



## 项目 16：构建全面上云（2026-12-06）

- 新增 build-blog / build-guestbook / build-rag 三条 Actions 流水线，与导航站共四条
- 四个自研服务全部改用私有仓库 latest 镜像；deploy.sh v3 每分钟比对四个镜像 ID
- 服务器从此只拉取不构建，根治项目 15 构建压爆内存的事故；实测发博客新文章全自动上线



## 项目 17：全站监控与告警（2026-12-06）

- Uptime Kuma 监控补齐到 6 个站点（仓库站把 401 设为可接受状态码）
- 接入 Server酱微信通知：默认开启并应用到全部监控
- 实测演练：停掉博客容器，微信约 1 分钟收到 Down 告警，恢复后收到 Up 通知



## 项目 18：RAG 语料补全（2026-12-07）

- ask 站语料从项目 01–09 补齐到 01–17（17 篇笔记，47 个片段）
- 问答页新增轻量 Markdown 渲染，回答中的 ** 等记号不再原样显示



## 项目 19：清尾巴专场（2026-12-07）

- RAG 检索片段 4→8（改善明显；个别段落仍受向量相似度限制，记账待换策略）
- MySQL 时区设为 +08:00，留言板新留言显示北京时间
- 备份排除 RAG 模型缓存，项目包 54M → 587K



## 项目 20：MySQL 主从复制（2026-12-07）

- 新增从库容器 my-mysql-replica（第 11 个容器），独立数据卷，只读
- 主库开启 binlog + GTID，专用 repl 账号走 GTID 自动定位复制
- 验收：SHOW REPLICA STATUS 双 Yes、延迟 0 秒；网页新留言从库立即查到



## 项目 21：异地备份（2026-12-07）

- SSH 密钥登录打通，PowerShell 可免密直连服务器
- pull-backup.ps1 拉最新一批备份回本地 D:\AI\muse\backups-offsite，任务计划每周日 10:00 自动跑
- 异地只拉 4 个不可再生包（项目/证书/监控/数据库）；registry_data 跳过，镜像可由 CI 从代码重建



## 项目 22：仓库垃圾回收（2026-12-07）

- registry-cleanup.sh 删除 20 个 SHA 存档标签（保留 latest 与 1.0/1.1/1.2），GC 后仓库 429.8M → 24.8M
- 仓库删除功能需显式开启 REGISTRY_STORAGE_DELETE_ENABLED；脚本 v3 已加护栏：与 latest 共用 digest 的标签一律跳过



## 项目 23：RAG 检索升级（2026-12-07）

- 文档优先检索：问题点名项目时锁定整篇笔记，泛问才走向量 TOP_K；老考题"项目 16 怎么做的"已能完整答出做法细节
- 语料补齐至 22 篇 / 127 段；博客同步补至 22 篇



## 项目 24：读写分离（2026-12-07）

- 留言板写走主库、读走从库（X-DB 响应头可验），从库故障自动回落主库
- 从库本地补建 guestbook 只读账号（SELECT）；账号不在业务库里，导数据时要单独处理



## 项目 25：RAG 向量存盘（2026-12-07）

- 索引落盘复用：启动先验笔记指纹，没变直接读盘，重启由 10+ 分钟降到 3 秒；笔记有改动才全量重建
- 向量模型改懒加载，点名项目的问题连模型都不用加载



## 项目 26：Claudian 知识库 AI 管家

- 先给 Obsidian 仓库做 Git 备份（初始提交 081df48），再动工
- 没选 Claude Code：订阅有封号风险（节点问题），且能力过剩；改用 Claudian 插件 + DeepSeek 官方的 DeepSeek Harness（dsh 0.2.2-rc.5）当发动机，烧现成的 DeepSeek API 余额
- 本地装 Node.js 后 npm 全局装 dsh，Claudian 自动检测到它；模型选 DeepSeek-V4.1-Flash 为默认、V4-Pro 备用
- 给管家立了《00-管家规则》：命名与结构规范、大白话风格、工作纪律（改老文件先报计划、只读检查可直接做、不碰配置目录、不动 Git）
- 首次体检：27 篇笔记里 107 条概念链接、88 个概念，100% 是空链接，笔记全是孤岛；文件名规范全员合格
- 第一批施工：补建 10 篇高频概念笔记（约 9900 字，内容只取自仓库原文），已解析链接从 0 涨到 60 条，抽查《反向代理》质量合格
- 剩余 78 个概念和课程笔记补链接列为管家的后续日常任务



## 项目 27：RAG 补语料 23–26

- 把项目 23、24、25、26 的复盘笔记打包喂进问答站，语料 22 篇 → 26 篇，片段 127 → 152
- 喂料插曲：rag-data 目录权限是早期 root 操作留下的，scp 直传被拒，改走家目录中转 + sudo 解包
- 重建触发全量向量化后内存挤兑第三次发作，且最重：swap 2.0G 吃满 100%，先停从库不够、再停主库才让索引磨完（152 片段已存盘）
- 挤兑把 SSH 和 OrcaTerm 双双挤下线（登录代理分不到资源，报 ResourceUnavailable），最终用腾讯云控制台重启实例恢复：11 容器自启全回，deploy.sh 又把停着的主从拉起
- 验收：问"项目 26 的知识库 AI 管家是怎么搭起来的"，答出备份提交号、选型、装发动机步骤和管家规则，参考片段全部命中项目 26 笔记
- 结论：2G 机器已到"全量重建必出事"的临界，后续喂料要先停更多服务或换重建姿势



## 项目 28：RAG 增量向量化

- 索引升级 v2 格式：逐篇笔记单独存 SHA-256 指纹和片段数，向量按文件顺序排布、复用时按区间切片
- build_index 改为增量：没变的笔记整段向量直接复用，只重算新增/改过的，删掉的自动移除
- 上线前本地五阶段测试（假模型桩）：冷启动全量、没变算 0、新增只算 1 篇、改只算 1 篇、删算 0，全过
- 部署时旧 v1 索引对不上号，自动做了最后一次全量重建（152 片段，先停从库护航），v2 落盘；之后重启 0.8 秒读盘就绪
- 实弹验收：喂项目 28 复盘（第 27 篇），日志"26 篇没变直接复用，1 篇新增/改动重算 6 个片段；总计 158 个片段"，全程没停任何服务——项目 27 那种挤兑到重启的喂料事故根治



## 项目 29：管家第二批（概念笔记续建）

- 管家先只读体检：全库 41 篇，项目复盘概念链接 120 处、已解析 26、空链接 87 种，孤儿只剩两篇课程笔记
- 续建 8 篇概念笔记（CI-CD 与自动部署、主从复制、内存与 swap、监控与告警、缓存与失效检查、全量重建与增量更新、故障恢复与自启策略、文件权限与属主），已解析 26 → 45，空概念 87 → 75
- 四组同义名统一 + 斜杠坏链接改名 CI-CD：共改 10 处旧链接，只动目标名、正文未动；全库检索确认旧名 0 残留
- 抽查《内存与 swap》：项目 15/23/27/28 四次事故的数字逐条对得上
- 两篇课程笔记文末各补「概念链接」小节（容器云 +12 条、虚拟化 +6 条），全库链接 181 → 199，严格孤儿 2 → 0
- 全库现状：49 篇笔记（项目复盘 28、概念笔记 18、课程笔记 2、规则 1）



## 项目 30：仓库垃圾回收二期 + 每月定时

- 盘点：项目 22 清理后仅半个月，仓库又从 24.8M 涨到 509M，四个仓库共 15 个 SHA 标签
- 跑 v3 清理：删除 12 个 SHA 标签（全部 HTTP 202），各仓库与 latest 同摘要的最新 SHA 被保护跳过，1.0/1.1/1.2 与 latest 完好
- 垃圾回收后 509M → 27M；验收拉取 ysk-nav:latest 与 1.2 均正常
- 脚本升级 v4：仓库密码改从服务器 .env 的 REGISTRY_PASSWORD 读取（找不到密码时报错退出、不会卡住），删标签后自动停仓库、跑 garbage-collect、再启动，并打印清理前后体积
- 无人值守实测：关掉标准输入运行通过，0 个 blob 误删
- 服务器 crontab 新增每月 1 号 04:30 自动执行，日志写入 ~/registry-cleanup.log



## 项目 31：让自动部署会喊疼（deploy.sh v4）

- v3 的盲区：fetch/pull 不验成败、拉镜像的报错被吞掉、最后无条件打印"部署完成"，失败全靠人肉发现
- v4 每一步查退出码，失败在 deploy.log 写明"部署失败：<环节>：<原因>"，"部署完成"只在真成功时打印
- 告警状态机（.deploy-state 跨分钟记忆）：同一故障连续失败 2 次才发方糖微信（防抖），同故障不重发，恢复后发一条恢复通知；SendKey 存服务器 .env
- 与月度清理协作：清理脚本 v4.1 停仓库前放 .deploy-pause 暂停牌，部署跳过该轮防误报；两个状态文件已加入 .gitignore
- 真实事故：服务器上 chmod 改过清理脚本权限，堵住 pull 约 9 分钟，v3 全程照打"部署完成"；修复后改用 bash 调用脚本，杜绝复发
- 停机演练：停仓库后两轮拉取失败（502），微信红色告警到达；恢复后状态回 OK 并发恢复通知。期间还发现 compose up -d 会顺手救活被停的服务



## 项目 32：博客攒批二期 + 问答站同步喂料

- 待发区四篇博文（项目 28–31）打包上线，博客 27 → 31 篇，顶部为 31/30/29/28
- 插曲：第一次推送把四篇解压到了仓库根目录（没进 blog/content/posts/），build-blog 的路径过滤未触发，博客无变化；看 commit 文件路径破案，Move-Item 挪正后重推成功
- 教训：给 sk 的博客包要带完整相对路径打包，"根目录解压+推送"是他的固定习惯，打包格式不能悄悄改
- 同步喂料：项目 31 笔记喂入问答站，增量只重算 1 篇，总语料 30 篇 / 178 片段
- 对齐状态：博客 31 篇、问答站 30 篇、导航页 31 个项目；项目 32 的笔记与博文攒入下一批



## 项目 33：管家第三批（补回链 + 续概念）

- 体检：全库 53 篇、链接 224 处、已解析 58.9%；无入链笔记实际 10 篇（项目 13/14/19/26/29/30/31/32 + 两篇课程笔记）
- 回链 5 处：优先"原文已点名、只差方括号"与真因果（项目 10 的尾巴由 19 结清、项目 27 验收问的是 26 的笔记）；管家自否两条硬凑备选
- 新建 8 篇概念笔记：读写分离、最终一致性、Kubernetes 三件套、期望状态与自愈、声明式 vs 命令式、垃圾回收与引用计数、知识库体检、空链接与孤儿笔记
- 修错：10 处缺 obsidian- 前缀的坏链接清零，3 处 [[定时任务与 cron]] 统一为 cron 定时任务；规则文件按批准加一句历史链接
- 结果：61 篇（概念 26），链接 254，已解析 73.2%，空概念 67；无入链 10 → 3（只剩项目 32 与两篇课程笔记）
- 抽查《期望状态与自愈》：8 秒补位、drain 不再平衡、约 5 分钟容错期与项目 13/14 记录一致



## 项目 34：MySQL 索引实战

- 实验表 messages_lab 克隆真表结构灌 10 万行（名字 1000 个轮换、时间摊满一年），真表 6 条留言全程未动，实验完删表
- 基线（按 name 查命中 100 行）：type=ALL、key=NULL，EXPLAIN ANALYZE 实测扫描 100000 行约 28ms；按 created_at 排序出现 Using filesort
- 建 idx_name 后：Index lookup 只碰 100 行、0.33ms，成本 10103 → 35；建 idx_created 后 filesort 消失，变 Backward index scan 读满 100 条即停
- 复合索引 (name, created_at)：组合查询 key_len=87 两列全用且免排序；删单列索引后只查 name 仍可用（key_len=82）；只查 created_at 跳过最左列则失效回 ALL
- 结论：生产表不加新索引（数据量小、应用按 id 倒序走主键）；索引有空间与写入代价，按真实查询决定
- 插曲：WITH 写在 INSERT 前被 MySQL 拒绝（1064），WITH 需放在 INSERT 之后



## 项目 35：K8s 滚动更新实战

- 开场抢修：ysk3 集群控制面 API 端口映射丢失（docker port 为空）暂不可用；ysk 集群经 kind export kubeconfig 恢复，改用单节点做实验
- 本地构建 navsite:v1/v2 两版镜像 kind load 入集群；Deployment navroll 3 副本，策略 maxSurge=1、maxUnavailable=0
- 更新 V1→V2 成功（ReplicaSet 换代 67794f8b67）；rollout undo 回滚 V1 成功，history 保留版本记录
- 探针两堂课：port-forward 钉在单个 Pod 上，更新前隧道先死、本地探活满屏 FAILED 是观测通道故障而非服务故障；改用集群内 probe Pod 经 Service 探测后，回滚全程约 15 次仅 1 次失败（新旧交替秒的端点摘除竞态）
- 杂项：本地 8080 被占用改用 18080；curl 镜像拉取慢致 probe 就绪等了约 3 分钟；实验后删除 probe Pod，navroll 保留



## 项目 36：镜像双架构构建

- 导航站与博客两条 Actions 流水线改用 buildx 双架构构建（linux/amd64 + linux/arm64）：一个 latest 标签底下挂两份镜像，docker pull 自动按机器架构取对应的，为甲骨文 ARM 免费机铺路
- 流水线新增 setup-qemu 与 setup-buildx 两步；provenance: false 让镜像索引只含两个架构条目
- 博客 Dockerfile 构建阶段加 --platform=$BUILDPLATFORM：Hugo 二进制写死 amd64，构建阶段固定用构建机架构原生跑，生成的静态文件与架构无关，再装进双架构 nginx 底座
- 验收：docker buildx imagetools inspect 显示两个镜像均为 OCI image index，各含 amd64/arm64 两份；服务器拉新版换容器后两站正常
- 留言板/问答站两个 Python 镜像暂缓多架构（模拟构建慢且易翻车），等 ARM 机器到手再处理



## 项目 37：备份恢复演练

- 把异地备份里的留言板数据库 dump 恢复进临时 MySQL 容器，3 条留言完整回来；project/kuma_data/caddy_data 三个包逐个验了关键文件（.env、kuma.db、证书私钥都在）
- 演练暴露的短板：服务器每周备份 + 电脑每周拉取，最坏丢 7 天数据；演练时异地快照已是两天半前，线上 6 条留言备份里只有 3 条
- 整改：服务器 backup.sh 改每天 03:00；电脑 PullServerBackup 任务改每天 10:00 并开启错过补跑；pull-backup.ps1 加 14 代轮换
- 结论：没演练过的备份等于没有；恢复链路全程验通，RPO 从最坏 7 天降到 1 天



## 项目 38：留言板双实例负载均衡

- 留言板加第二个实例 guestbook2（同镜像、同 MySQL 主从、同 Redis 缓存），Caddy 双上游轮询分发（lb_policy round_robin）+ 每 10 秒探活（health_uri /）+ 失败换实例重试（lb_try_duration 5s）
- 留言板代码加 X-Instance 响应头（INSTANCE_NAME 环境变量标识实例），验收连发 6 请求严格交替 guestbook-1/guestbook-2
- 故障演练：docker stop my-guestbook 后 6 请求全由 guestbook-2 接住、状态码全 200；start 恢复后探活自动加回轮询
- 前提是服务无状态（状态全在 MySQL/Redis）；MySQL 与 Redis 仍是单点，是后续高可用的课题



## 项目 39：Obsidian 管家第四批

- 新建 8 篇概念笔记：负载均衡、健康检查与探活、无状态服务与横向扩展、多架构镜像与 manifest、索引与 B+ 树、Kubernetes 调度与节点管理、DaemonSet、kind 与本地集群
- 全库 75 篇 md（复盘 38、概念 34、课程 2、规则 1），双链 332 条，解析率 73.7% → 80.1%，空链接概念 75 → 65，孤儿笔记 9 → 5
- 两处授权小修：项目 10 的 [[健康检查 healthcheck]] 改指向《健康检查与探活》，项目 35 的 [[Kubernetes 三件套]] 改为全名
- 没做过的内容（云负载均衡、会话粘性、PDB 等）一律标待确认，不编造



## 项目 40：Obsidian 管家第五批

- 管家（Claudian + DeepSeek）先体检再动笔：全库 76 篇、解析率 79.3%，新建 8 篇概念笔记（高可用、节点级自愈与容错期、数据卷与有状态服务、优雅降级、缓存旁路、LRU、规则文件与工作纪律、发版流程：构建-推送-拉取），约 1.38 万字
- 孤儿笔记 6 → 0，全靠新笔记回链，没硬改老文件；解析率 79.3% → 85.5%，空链接 67 → 57
- 发版流程新建独立笔记，不并入发布流程；缓存旁路 / LRU 文件名保持概念名，旧名用 frontmatter 别名接住



## 项目 41：Obsidian 管家第六批

- 管家（Claudian + DeepSeek）先体检再动笔：全库 85 篇、解析率 85.2%，新建 8 篇概念笔记（缓存失效与 TTL、Redis 与缓存、构建与运行分离、版本标签与回滚、故障处理流程、多阶段构建、故障演练、GitHub Actions），约 1.3 万字
- 解析率 85.2% → 89.0%，空链接 59 → 49，孤儿 2 → 0；新笔记没引入任何新空链
- 规则文件更新 4 处，改完复测发现分母 443 → 444，又修正两处——改完老文件必须复测



## 项目 42：Obsidian 管家第七批

- 管家（Claudian + DeepSeek）先体检再动笔：全库 94 篇、解析率 89.1%，新建 8 篇概念笔记（Git 双远程、密钥管理：Secrets、Dockerfile 指令、技术债、内容指纹与哈希、懒加载、3-2-1 备份原则、故障闭环：救火到根治），共 13146 字
- 解析率 89.1% → 92.3%，空链接 49 → 41，孤儿 1 → 0；新笔记引入 85 条链接全部命中，没产生任何新空链
- 规则文件全量更新并补第七批历史，顺带订正两处旧错；口径乌龙查清了——项目 40 的数字本身自洽，改的是项目 41 那句引用措辞



## 项目 43：kind 三节点集群复活与排空演练

- 本来要重建 ysk3：Docker Desktop 重启后控制面的 API 端口映射（65240）自己回来了，三节点全部 Ready，导航部署 2/2，port-forward + curl 验证页面能打开——下结论前先重启 Docker
- 排空演练：`kubectl drain ysk3-worker` 驱逐两个导航 Pod，22 秒后在 worker2 上跑起来，页面照样能打开，服务没断；最后 `kubectl uncordon` 恢复全部节点 Ready
- 教训：调度器不保证均匀分布（两个 Pod 本来挤在一个节点上）；port-forward 钉住单个 Pod，排空时转发会断，要重建



## 项目 44：Obsidian 管家第八批

- 管家（Claudian + DeepSeek）先体检再动笔：全库 104 篇、解析率 92.5%，新建 8 篇概念笔记（环境变量与密钥管理、构建上下文与 .dockerignore、容器时区、备份内容治理、SSH 密钥登录、软件生命周期与 EOL、复制延迟、混合检索与文档优先），共 16350 字
- 解析率 92.5% → 95.4%，空链接 41 → 29，孤儿 2 → 0；新笔记引入 77 条链接全部命中，没产生任何新空链
- 收尾多做两件：规则文件历史记录里链上项目 42、43 复盘清掉孤儿；同义词合并 3 组（定时任务与 cron、时区、GTID），全用别名接住，规则文件里新立一条"同义并入已有笔记"的规矩



## 项目 45：Obsidian 管家第九批

- 管家（Claudian + DeepSeek）先体检、再判同义词、最后动笔：全库 114 篇、解析率 95.5%，9 组同义词 4 组并入（只加别名）、5 组独立成篇；新建 8 篇概念笔记（Docker 镜像、容器与端口映射、Docker Compose 常用命令、OCI 镜像格式、向量与余弦相似度、Embedding 模型、防火墙与端口放行、Linux 用户组与权限、子域名与 DNS 记录），共 15839 字
- 解析率 95.5% → 97.8%，空链接 29 → 16，孤儿 1 → 0；新笔记引入 102 条链接全部命中，没产生任何新空链
- DNS 合并没目标（子域名与 DNS 记录本身也是空链），改成"合并成一篇新笔记"加别名接住；收尾顺手改掉构建与运行分离里两句过时的话，规则文件按实测 743 条落盘



## 项目 46：Obsidian 管家第十批

- 管家（Claudian + DeepSeek）先体检、再判同义词、最后动笔：全库 123 篇、解析率 97.7%，新建 8 篇概念笔记（关系型数据库与表、SQL 查询：SELECT、参数化查询与 SQL 注入、字符集 utf8mb4、XSS 与 textContent、HTTPS 与证书、服务认证：htpasswd 与 bcrypt、云服务器选购：轻量 vs CVM），共 17230 字
- 解析率 97.7% → 99.0%，空链接 17 → 8，孤儿 1 → 0；新笔记引入 67 条链接全部命中，没产生任何新空链
- 同义词只判出 1 组（项目 45 复盘里我写错的带空格写法，别名并入）；误报与状态码判为从属关系不是同义词，保持独立留到下一批



## 项目 47：Obsidian 管家第十一批

- 管家（Claudian + DeepSeek）先体检再动笔：全库 132 篇、解析率 99.03%，新建最后 8 篇概念笔记（Shell 脚本基础、静态站点生成器、Markdown 渲染、代码与数据分离、Git 备份与回滚、Agent 与工具分层、WSL2 踩坑-Virtual Machine Platform、误报与状态码），共 18712 字
- 解析率 99.03% → 100%，空链接 8 → 0，孤儿 1 → 0；新笔记引入 108 条链接全部命中，没产生任何新空链
- 从第四批体检时的 75 个空链接、73.7%，到今天 0 个、100%——补书的队列到此结束



## 项目 48：博客 39–47 九篇齐发

- 批量发布博客 39–47 共 9 篇，博客 38 → 47 篇；同步喂问答站笔记 39–47，问答站 37 → 46 条笔记
- 这批 9 篇里 7 篇是管家批次（39–42、44–47），1 篇是 kind 集群复活与排空演练（43）



## 项目 49：给博客加站内搜索

- 博客 47 篇文章可搜：构建时用 Pagefind v1.6.0 生成静态索引，博客上加 /search/ 搜索页（PagefindUI），不用数据库、不用多一台服务
- 改 5 个文件：Dockerfile 加 Pagefind 构建命令、页眉加"搜索文章"入口、首页列表排除在索引外、新增搜索页模板和搜索页
- 本地实测：Hugo 建站 + 索引全跑通，5799 个词，中文词确认在索引里；索引随每次博客构建自动更新
