# 博客镜像：构建阶段用 Hugo 把 Markdown 生成静态站，运行阶段用 nginx 托管
# 构建阶段固定用构建机自己的架构（$BUILDPLATFORM）：Hugo 生成的是静态文件，跟架构无关；
# 最终镜像按目标架构（amd64/arm64）各出一份，nginx 底座本身就是多架构的
FROM --platform=$BUILDPLATFORM debian:bookworm-slim AS build
ADD https://github.com/gohugoio/hugo/releases/download/v0.152.2/hugo_extended_0.152.2_linux-amd64.tar.gz /tmp/hugo.tar.gz
RUN tar -xzf /tmp/hugo.tar.gz -C /usr/local/bin hugo
WORKDIR /src
COPY . .
RUN hugo --minify

FROM nginx:alpine
COPY --from=build /src/public /usr/share/nginx/html
