---
title: "项目 20 复盘：MySQL 主从复制（2026-12-07）"
date: 2026-12-07
---

给留言板的 MySQL 配了一个从库 my-mysql-replica（第 11 个容器）：主库写一条留言，从库几秒内自己抄过去，两边数据始终一致。容器云课程里讲过的 MySQL 主从，这次亲手搭通了。

## 这到底有什么用（大白话版）

把主库想成店里唯一一本手写账本：记账的人（主库）每写一笔，旁边站个抄写员（从库）立刻誊抄到另一本一模一样的账本上。好处有三：一是账本丢了/烧了还有副本，数据不至于全没；二是查账的人多了，可以让他们去翻副本，别都挤在记账的人身边；三是给主库做维护时，副本还能顶一阵。这套东西有个正式名字，叫**主从复制**，是几乎所有正经网站数据库的标配。注意它和备份的区别：复制是"实时同款副本"，主库手滑删错数据，从库也会跟着删错——所以它不能替代项目 06/10 的备份，两件事各管一段。

## 做了什么

- 主库（my-mysql）新增参数：`--server-id=1`、`--log-bin=mysql-bin`（开流水账）、`--binlog-format=ROW`、`--gtid-mode=ON`、`--enforce-gtid-consistency=ON`，重启后开始记 binlog。
- 新增从库容器 my-mysql-replica：mysql:8.0、server-id=2、独立数据卷 mysql_replica_data、`--read-only=ON`（防误写）、内存上限比主库更小（128M buffer pool，照顾 2G 小服务器）。
- 主库建专用复制账号 repl（mysql_native_password），只给 REPLICATION SLAVE 一个权限——最小权限原则又出现了一次。
- 打底：mysqldump 从主库导出 guestbook 库（--single-transaction --set-gtid-purged=ON --databases），管道直接灌进从库，当时 3 条留言全数到位。
- 从库执行 CHANGE REPLICATION SOURCE（SOURCE_AUTO_POSITION=1 走 GTID 自动定位）+ START REPLICA。

## 验收证据

- SHOW REPLICA STATUS：Replica_IO_Running=Yes、Replica_SQL_Running=Yes、Seconds_Behind_Source=0、Last_Errno=0。
- 网页端新发一条留言后，从库 SELECT 立刻查到新行（id=4），主库写、从库跟，端到端打通。

## 踩的坑

- 把带占位密码的整段 SQL 一次性粘贴进去，从库拿假密码连主库被拒。无损修复：STOP REPLICA → 单独 CHANGE … SOURCE_PASSWORD 改对 → START REPLICA。教训：带占位符的命令要逐条粘、先改再回车。
- mysqldump 的 GTID Warning 只是提醒"单库导出"，不是错误，老规矩：先看懂警告再慌。
- 在 MySQL 里敲 shell 命令前要先 exit——两个世界别串台（这次提前问了一句，没踩实）。

## 核心认知

- binlog 是主库的流水账；复制 = 从库拉账 + 重演，所以从库天生比主库慢半拍（这里延迟 0 秒是因为量小）。
- GTID 给每笔事务发全球唯一编号，断线重连报编号就能续上，不用人工算文件位置。
- 复制 ≠ 备份：复制防"机器坏"，备份防"人手滑 + 机器坏"，两个都要有。
- 从库数据不用再单独备份：它坏了，大不了从主库重新打底再抄一遍。
- 留言板程序目前仍只连主库；读写分离（读走从库）是下一步的候选，没做不影响复制本身成立。

## 概念链接

- 主从复制与 binlog
- GTID 与自动定位
- 复制延迟
- 最小权限原则
- 备份策略与保留轮换
