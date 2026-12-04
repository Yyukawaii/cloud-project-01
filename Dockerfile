# 项目 07：亲手造的导航站镜像
# 以官方 nginx 为地基，把自己的网页烤进镜像里
FROM nginx:alpine

LABEL maintainer="sk" description="杨胜凯的个人导航站镜像"

COPY html/ /usr/share/nginx/html/

EXPOSE 80
