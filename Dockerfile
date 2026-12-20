# 项目 07：亲手造的导航站镜像
# 以官方 nginx 为地基，把自己的网页烤进镜像里
FROM nginx:alpine
# 构建时升级系统包，修掉基础镜像里已知的高危漏洞（项目62 Trivy 门禁）
RUN apk upgrade --no-cache

LABEL maintainer="sk" description="杨胜凯的个人导航站镜像"

COPY html/ /usr/share/nginx/html/

EXPOSE 80
