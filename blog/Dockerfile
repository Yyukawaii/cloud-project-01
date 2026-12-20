# 博客镜像：构建阶段用 Hugo 把 Markdown 生成静态站，再用 Pagefind 给全站建搜索索引；运行阶段用 nginx 托管
# 构建阶段固定用构建机自己的架构（$BUILDPLATFORM）：Hugo 生成的是静态文件，跟架构无关；
# 最终镜像按目标架构（amd64/arm64）各出一份，nginx 底座本身就是多架构的
# Pagefind 必须用 extended 版：标准版不会切中文词，搜“负载均衡”会返回 0 条；extended 版带 ICU 中文分词
FROM --platform=$BUILDPLATFORM debian:bookworm-slim AS build
ADD https://github.com/gohugoio/hugo/releases/download/v0.152.2/hugo_extended_0.152.2_linux-amd64.tar.gz /tmp/hugo.tar.gz
RUN tar -xzf /tmp/hugo.tar.gz -C /usr/local/bin hugo
ADD https://github.com/Pagefind/pagefind/releases/download/v1.6.0/pagefind_extended-v1.6.0-x86_64-unknown-linux-musl.tar.gz /tmp/pagefind.tar.gz
RUN tar -xzf /tmp/pagefind.tar.gz -C /usr/local/bin pagefind_extended && mv /usr/local/bin/pagefind_extended /usr/local/bin/pagefind
WORKDIR /src
COPY . .
RUN hugo --minify && pagefind --site public

FROM nginx:alpine
# 构建时升级系统包，修掉基础镜像里已知的高危漏洞（项目62 Trivy 门禁）
RUN apk upgrade --no-cache
COPY --from=build /src/public /usr/share/nginx/html
