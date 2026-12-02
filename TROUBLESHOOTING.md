# 今晚排错卡：个人学习导航站（Docker）

只在报错时看这一页，别提前背。

## 1. 先确认 Docker 在跑
- Windows：先打开 Docker Desktop，等右下角变绿 / 显示 Running，再回终端跑命令。
- 终端里跑 `docker ps`，能列出表（哪怕是空表）就说明 Docker 在跑；如果报 `error during connect` / `pipe/docker_engine`，就是 Docker Desktop 还没启动。

## 2. `docker compose up -d` 报端口被占
报错里有 `port is already allocated` / `Bind for 0.0.0.0:8080 failed`：
- 先查是谁占了 8080：`docker ps --filter publish=8080`
- 最简单的办法：改端口，不用去杀别的程序。把 `docker-compose.yml` 里的 `"8080:80"` 改成 `"8081:80"`，再跑 `docker compose up -d`，浏览器打开 http://localhost:8081
- 注意：如果第一次启动失败留下一个建好的容器，改完端口后先跑 `docker compose down` 再 `up -d`，别直接点 Docker Desktop 里的 Start。

## 3. 页面打不开 http://localhost:8080
- 先跑 `docker compose ps`：`my-first-site` 必须是 Up 状态。
- 再跑 `docker compose logs`，看最后几行有没有报错。
- 确认你是在解压后的 `cloud-project-01` 文件夹里跑的命令，不是在别的文件夹。

## 4. `docker` 命令找不到
- 说明还没装 Docker Desktop，或装完没重启终端。关掉终端重开一个再试。
- Windows 装 Docker Desktop 时会装 WSL2，第一次装 + 重启大概 20–30 分钟，别等到晚上才开始装。

## 验收标准
`docker compose ps` 显示 Up，浏览器打开 http://localhost:8080（或改后的 8081）能看到“你好，我是 sk”，就截图发给 Muse，今晚就算做完了。
