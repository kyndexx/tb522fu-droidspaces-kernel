# Changelog · 更新记录

## [v1.0.0](https://github.com/kyndexx/tb522fu-droidspaces-kernel/releases/tag/v1.0.0) · 2026-12-29

First release for the Chinese TB522FU on ZUXOS `2.5.10.076_ST_261103`.
Based on Google GKI 6.6.139, build 16023396.

- Enabled System V IPC, POSIX message queues, IPC and PID namespaces, devtmpfs and the netfilter address type match.
- Adapted the [SYSVIPC patch by nullptr-t-oss](docs/provenance.md) to keep `task_struct` the same size. Included the original GKI certificate for verifying kernel modules.
- Tested Fedora 45 with systemd and IPv4 NAT in Droidspaces. The test device used KernelSU LKM via a separately patched `init_boot`.

[Test notes](docs/compatibility.md) · [Build and verification](docs/source.md)

### 简体中文

首版适配国行 TB522FU，系统版本为 ZUXOS `2.5.10.076_ST_261103`。内核基于 Google GKI 6.6.139，构建编号 16023396。

- 启用了 System V IPC、POSIX 消息队列、IPC 和 PID 命名空间、devtmpfs 以及 netfilter 地址类型匹配。
- 按 6.6.139 的布局调整了 [nullptr-t-oss 的 SYSVIPC 补丁](docs/zh-CN/provenance.md)，保持 `task_struct` 大小不变。保留了原版 GKI 的模块验签证书。
- 在 Droidspaces 下测试了 Fedora 45、systemd 和 IPv4 NAT。测试设备单独修补了 `init_boot`，通过 LKM 模式加载 KernelSU。

[实测记录](docs/zh-CN/compatibility.md) · [编译和校验](docs/zh-CN/source.md)
