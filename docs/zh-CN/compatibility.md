# TB522FU 兼容性

[English](../compatibility.md) · 简体中文 · [安装](installation.md) · [备份与恢复](recovery.md)

## 实测结果

Droidspaces 7.6.0 的运行条件检查通过。Fedora 45 ARM64 基础容器和 KDE 桌面容器均可使用 systemd 和 IPv4 NAT。

| 功能 | 结果 |
| --- | --- |
| Android 启动 | 首次启动和正常重启均成功。SELinux 为 `Enforcing`，Wi-Fi 获取 IPv4 地址，493 个已加载模块均为 `Live`。 |
| 容器 | 支持 PID、IPC 和网络命名空间、devtmpfs、ext4、loop、cgroup v2、veth、网桥及 OverlayFS。 |
| Fedora | 两个容器的 PID 1 均为 systemd，通过 HTTPS 访问 Fedora 镜像站均返回 HTTP 200。基础容器中的测试文件在容器重启和平板重启后均可读取。 |
| 桌面 | Anland 5.24 可显示 KDE Plasma 6.8.4 Wayland 会话。应用菜单和 Fcitx5 拼音输入正常。 |
| 图形 | KWin 通过 Freedreno 在 Adreno 830 上使用 OpenGL ES 合成。Xwayland 下 `glxinfo -B` 显示直接渲染和硬件加速均已启用。 |

桌面测试另行安装了适配版 KWin、Xwayland 和 Mesa 27.0.0-devel。

## 已知问题

- **容器功能**　不支持用户命名空间（`USER_NS`）、带 ID 映射的绑定挂载、macvlan、IPv6 NAT、CPU 限额和进程数限制。
- **桌面服务**　systemd-networkd 和 systemd-udevd 未满足启动条件，rtkit 和 UPower 报权限错误。桌面启动音服务未能运行，音频测试仅使用静音流。
- **Vulkan**　Mesa 探测设备时有告警。`vulkaninfo` 能列出 Turnip，尚未测试 Vulkan 应用。

## 测试环境

| 项目 | 版本或设置 |
| --- | --- |
| 设备 | 国行拯救者 Y900 13（TB522FU，SM8750P），Bootloader 已解锁，B 槽 |
| 固件 | Android 17，`TB522FU_CN_OPEN_USER_Q32800.1_A17_ZUXOS_2.5.10.076_ST_261103` |
| 内核 | `6.6.139-android15-8-g5d4cdf2ffe45-dirty-4k`，4 KiB 页 |
| 启动镜像 | 96 MiB，v4 镜像头，空 ramdisk，开发密钥签名 |
| Root | KernelSU 3.3.2 LKM，单独修补 `init_boot` |
| 后端 | Droidspaces 7.6.0，Daemon 模式 |

内核版本中的 `android15` 指 GKI 分支。其他固件、槽位、后端模式和 OTA 升级未测试，长时间休眠和触控手势未完整测试。9008 救援演练仅读取分区，未实际回刷。

## 内核 ABI

原版重编内核和适配版内核的导出符号表均与 Google GKI 构建 16023396 一致，共 9,628 行，包含 CRC。

BTF 对比覆盖 10 个结构体。仅 `task_struct` 新增两个可见成员，复用第 6–8 号预留位，大小仍为 4,800 字节。

| 成员 | 偏移（字节） | 大小（字节） |
| --- | ---: | ---: |
| `sysvsem` | 3,616 | 8 |
| `sysvshm` | 3,624 | 16 |

## 文件校验

2026-12-27 两次启动后读取的内核配置均与镜像一致。下表为刷入前的文件校验值，未回读整个分区。离线校验命令见[构建指南](source.md)。

| 文件 | SHA-256 |
| --- | --- |
| 启动镜像 | `71663c22cf610b0e3704b425525aac5717040a7dd4881be58621577eaa68d132` |
| 内嵌内核 `Image` | `420f6cd636ed3050e529b56689bdebfa1cdd40dd018135a8a9f042628a8a42ce` |
| [内核配置](../../configs/tested.config) | `0088d7d48dd562af143205a7ae5b2766c70672c34409822bfd1de6392219e532` |
