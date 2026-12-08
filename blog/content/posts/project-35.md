---
title: "项目 35 复盘：K8s 滚动更新实战（2026-12-08）"
date: 2026-12-08
---

滚动更新像给行驶中的列车换车厢：一节一节换，车不停、乘客无感；换错了一键换回去。这一课在本地 kind 集群里把一个 3 副本的站点从 V1 滚到 V2、再回滚到 V1，全程用探针盯着，亲眼看"更新"和"可用"如何同时成立。顺带学到一个更值钱的教训：探针也会骗人——它测的是整条观测链，链断了会假装服务挂了。

## 这到底有什么用（大白话版）

滚动更新像给行驶中的列车换车厢：一节一节换，车不停、乘客无感；换错了一键换回去。这一课在本地 kind 集群里把一个 3 副本的站点从 V1 滚到 V2、再回滚到 V1，全程用探针盯着，亲眼看"更新"和"可用"如何同时成立。顺带学到一个更值钱的教训：探针也会骗人——它测的是整条观测链，链断了会假装服务挂了。

## 开场抢修：两个集群的不同命运

- ysk3 集群：节点容器都在跑，但控制面容器的 API 端口映射丢失（docker port 输出为空），kubeconfig 里的旧端口连不上，kind export 也因找不到端口失败——只能日后重建
- ysk 集群：端口活着（6443 → 127.0.0.1:50850），kind export kubeconfig 重写配置后恢复，项目 13 的 nav 部署还在岗
- 结论：kind 集群"容器在跑"不等于"集群可用"，API 端口映射才是命门

## 实验过程

- 本地构建 navsite:v1（蓝底版本一）/ v2（绿底版本二）两个镜像，kind load 装入 ysk 集群
- 新建 Deployment navroll：3 副本，策略 maxSurge=1、maxUnavailable=0（先起新、再下旧，可用数不许跌）
- 更新 V1→V2：kubectl set image 后 rollout 成功，Pod 换成新一代 ReplicaSet（67794f8b67）
- 回滚 V2→V1：kubectl rollout undo 成功，探针实录版本翻回 V1

## 探针的两堂课

1. 第一轮用 port-forward + 本地探活：更新开始前 12 秒，port-forward 隧道先死了（它钉在单个 Pod 上，Pod 没了隧道就断），探活随即满屏 FAILED——服务其实好好的，是观测通道先坏了。就像看店的窗户被关上，不是店关门
2. 改用集群内探针（probe Pod 经 Service 访问）：回滚全程约 15 次探测只丢 1 次，恰好发生在新旧交替的那一秒——Pod 终止与 Service 摘除端点之间存在竞态，请求可能撞上正在关门的 Pod。生产环境靠就绪探针、preStop 优雅退出和客户端重试来抹平这一下

## 其他细节

- 本地 8080 端口被占用，port-forward 改用 18080
- curl 镜像拉取慢：probe Pod ContainerCreating 约 3 分钟，两轮 kubectl wait 才就绪；exec 抢跑会报 container not found，其实是容器还没生出来
- rollout undo 有警告：它改的是线上状态、不更新 apply 的注解；本次回滚后线上镜像与 navroll.yaml（v1）正好重新一致
- 实验善后：删除 probe Pod，navroll 部署保留作常驻练习负载
