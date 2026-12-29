# 拯救者 Y900 13（TB522FU）Droidspaces 内核

[English](README.md) · 简体中文

基于 Google GKI 6.6.139，支持通过 [Droidspaces](https://github.com/ravindu644/Droidspaces-OSS) 运行 Linux 容器。已在国行 Y900 13 上测试 Fedora 45 和 KDE Plasma。

| 项目 | 实测配置 |
| --- | --- |
| 设备 | 联想拯救者 Y900 13 国行版（TB522FU，SM8750P） |
| 系统 | Android 17，ZUXOS `2.5.10.076_ST_261103` |
| 内核 | `6.6.139-android15-8-g5d4cdf2ffe45-dirty-4k` |
| Root | KernelSU 3.3.2 LKM，单独修补 `init_boot` |
| Droidspaces | 7.6.0，Daemon 模式 |
| 容器 | Fedora 45 ARM64，systemd，IPv4 NAT |

## 下载与安装

[v1.0.0](https://github.com/kyndexx/tb522fu-droidspaces-kernel/releases/tag/v1.0.0) · [启动镜像（96 MiB）](https://github.com/kyndexx/tb522fu-droidspaces-kernel/releases/download/v1.0.0/boot-tb522fu-6.6.139-v1.0.0.img) · [SHA256SUMS](https://github.com/kyndexx/tb522fu-droidspaces-kernel/releases/download/v1.0.0/SHA256SUMS) · [内核源码包（.tar.xz）](https://github.com/kyndexx/tb522fu-droidspaces-kernel/releases/download/v1.0.0/kernel-source-v1.0.0.tar.xz)

启动镜像未集成 Root。Droidspaces、Linux 发行版和桌面环境需另行安装。

- 仅适用于上表固件，实测槽位为 B。当前为 A 槽时请勿刷写或切槽。
- 镜像使用开发密钥签名，Bootloader 需保持解锁。
- Recovery 与 Android 共用 `boot` 中的内核。刷写前先备份原厂镜像和个人数据，准备独立的恢复方式。

[备份与恢复](docs/zh-CN/recovery.md) · [安装步骤](docs/zh-CN/installation.md) · [兼容性与已知问题](docs/zh-CN/compatibility.md)

## 内核源码

[source 分支](https://github.com/kyndexx/tb522fu-droidspaces-kernel/tree/source)提供 v1.0.0 对应的内核源码，基于 Google GKI 6.6.139。四个文件的具体改动见 [TB522FU 适配提交](https://github.com/kyndexx/tb522fu-droidspaces-kernel/commit/7c908b88745dec9ae221d54d6b75cbccca7bc503)。

构建脚本、实测内核配置和文档在 `main` 分支维护。

## 内核改动

- [内核配置](configs/tb522fu_defconfig)启用 System V IPC、POSIX 消息队列、IPC 和 PID 命名空间、devtmpfs 及 netfilter 地址类型匹配。
- [SYSVIPC 补丁](patches/tb522fu-sysvipc.patch)基于 nullptr-t-oss 的实现，按 6.6.139 的 `sched.h` 调整。新增字段复用 `task_struct` 的第 6–8 号预留位，结构体大小保持 4,800 字节。

[构建指南](docs/zh-CN/source.md) · [构建清单](manifests/manifest_16023396.xml) · [完整配置](configs/tested.config) · [来源与许可](docs/zh-CN/provenance.md) · [更新记录](CHANGELOG.md)
