# Lenovo Legion Y900 13 (TB522FU) — Droidspaces kernel

English · [简体中文](README_zh-CN.md)

Google GKI 6.6.139 with [Droidspaces](https://github.com/ravindu644/Droidspaces-OSS) support for the Chinese Y900 13.
Tested with Fedora 45 and KDE Plasma.

| Component | Tested configuration |
| --- | --- |
| Device | Lenovo Legion Y900 13, China (TB522FU, SM8750P) |
| Firmware | Android 17, ZUXOS `2.5.10.076_ST_261103` |
| Kernel | `6.6.139-android15-8-g5d4cdf2ffe45-dirty-4k` |
| Root | KernelSU 3.3.2 LKM via a separately patched `init_boot` |
| Droidspaces | 7.6.0, Daemon mode |
| Container | Fedora 45 ARM64, systemd, IPv4 NAT |

## Download and installation

[v1.0.0](https://github.com/kyndexx/tb522fu-droidspaces-kernel/releases/tag/v1.0.0) · [Boot image (96 MiB)](https://github.com/kyndexx/tb522fu-droidspaces-kernel/releases/download/v1.0.0/boot-tb522fu-6.6.139-v1.0.0.img) · [SHA256SUMS](https://github.com/kyndexx/tb522fu-droidspaces-kernel/releases/download/v1.0.0/SHA256SUMS) · [Kernel source (.tar.xz)](https://github.com/kyndexx/tb522fu-droidspaces-kernel/releases/download/v1.0.0/kernel-source-v1.0.0.tar.xz)

The boot image does not include root. Install Droidspaces, the Linux
distribution and the desktop environment separately.

- Use only with the firmware listed above. Only slot B was tested. If slot A is active, do not flash or switch slots.
- The image uses development keys. Keep the bootloader unlocked.
- Recovery and Android share the kernel in `boot`. Back up the stock image and personal data and prepare a recovery method that works without the kernel.

[Backup and recovery](docs/recovery.md) · [Installation](docs/installation.md) · [Compatibility and known issues](docs/compatibility.md)

## Kernel source

The [source branch](https://github.com/kyndexx/tb522fu-droidspaces-kernel/tree/source) contains the kernel tree for v1.0.0, based on Google GKI 6.6.139.
The [TB522FU commit](https://github.com/kyndexx/tb522fu-droidspaces-kernel/commit/7c908b88745dec9ae221d54d6b75cbccca7bc503) shows all four files changed for this device.

Build scripts, the tested kernel configuration and documentation are on `main`.

## Kernel changes

- The [config fragment](configs/tb522fu_defconfig) enables System V IPC, POSIX message queues, IPC and PID namespaces, devtmpfs and the netfilter address type match.
- The [SYSVIPC patch](patches/tb522fu-sysvipc.patch) adapts the work of nullptr-t-oss to `sched.h` in 6.6.139. The new fields occupy reserved slots 6–8 in `task_struct`, keeping its size at 4,800 bytes.

[Build guide](docs/source.md) · [Manifest](manifests/manifest_16023396.xml) · [Full config](configs/tested.config) · [Credits and licenses](docs/provenance.md) · [Changelog](CHANGELOG.md)
