# TB522FU 源码来源与许可

[English](../provenance.md) · [简体中文首页](../../README_zh-CN.md) · [源码与构建说明](source.md)

## Android 内核

实测内核基于 Google GKI 构建 **16023396**（`android15-6.6-2026-07_r5`）。
[构建清单](../../manifests/manifest_16023396.xml)固定了 34 个项目的版本，其中包括 [Android 通用内核提交 5d4cdf2ffe45](https://android.googlesource.com/kernel/common/+/5d4cdf2ffe450963010006be4b2f07e51702995b/) 和 [Kleaf 提交 f71dbd37ecb1](https://android.googlesource.com/kernel/build/+/f71dbd37ecb1a45fadbcce80d1beeb5fb1833166/)。
可用[清单中的 SHA-256](../../manifests/inputs.json) 核对 [Google CI 构建产物](https://ci.android.com/builds/submitted/16023396/kernel_aarch64/latest)、`sched.h`、补丁和配置片段。

内核的 [COPYING](https://android.googlesource.com/kernel/common/+/5d4cdf2ffe450963010006be4b2f07e51702995b/COPYING) 指定仅适用 GNU GPL 第 2 版，附有 [Linux 系统调用例外条款](https://android.googlesource.com/kernel/common/+/5d4cdf2ffe450963010006be4b2f07e51702995b/LICENSES/exceptions/Linux-syscall-note)。各文件中的许可声明仍然适用。
本仓库的 [LICENSE](../../LICENSE) 收录了该内核版本的 GPLv2 正文。项目自行编写的构建脚本和内核改动采用 GPL-2.0-only 许可。

## SYSVIPC 补丁

[nullptr-t-oss](https://github.com/nullptr-t-oss) 编写的原始补丁利用 `task_struct` 的 ABI 预留空间存放 SYSVIPC 字段。
TB522FU 的适配基于 [Droidspaces v7.6.0 随附的 6/7/8 号位补丁](https://github.com/ravindu644/Droidspaces-OSS/blob/v7.6.0/Documentation/resources/kernel-patches/GKI/below-kernel-6.12/001.GKI-below-6.12-fix_sysvipc_kabi_6_7_8.patch)。原补丁的日期为 **2026-04-08**，邮件头中的提交号为 `769a5cfdc17b98d8e0bd491d45f5651180e42196`。

独立补丁带有 `Signed-off-by` 署名，未单独声明许可证。
[三星内核提交](https://github.com/Kernels-by-ravindu644/samsung_kernel_a166p/commit/6d0294b19f59d700af30608087ba45155f0c9883)和 [Android 15 GKI 提交](https://github.com/Kernels-by-ravindu644/google_kernel_GKI-6.6.118-android15.8/commit/2d3f164bd38731eeb56f0e7149d91a4fac3c96f7) 都在采用 GPL-2.0 许可的头文件中加入了相同的代码，本项目据此按 GPLv2 使用这些改动。
两次提交的作者都是 nullptr-t-oss，提交者都是 ravindu644。另见 [GKI 头文件的 SPDX 声明](https://github.com/Kernels-by-ravindu644/google_kernel_GKI-6.6.118-android15.8/blob/2d3f164bd38731eeb56f0e7149d91a4fac3c96f7/include/linux/sched.h#L1)和[该源码树的 COPYING](https://github.com/Kernels-by-ravindu644/google_kernel_GKI-6.6.118-android15.8/blob/2d3f164bd38731eeb56f0e7149d91a4fac3c96f7/COPYING)。

### TB522FU 适配（kyndexx）

在 [6.6.139 调度器头文件](https://android.googlesource.com/kernel/common/+/5d4cdf2ffe450963010006be4b2f07e51702995b/include/linux/sched.h)中，**2026-12-27** 的 [TB522FU 补丁](../../patches/tb522fu-sysvipc.patch)将 `sysvsem` 移到第 6 号 KABI 预留位，`sysvshm` 移到第 7 和第 8 号预留位。
关闭 SYSVIPC 时，三个预留位保持原样。相邻的 `CONFIG_RV` 代码块没有改动。

[配置片段](../../configs/tb522fu_defconfig)启用容器所需功能，并加入从 Google CI 构建 16023396 的 `Image` 提取的模块验签公开证书。

### 还原编译时使用的调度器头文件

源码包中 `source/common/include/linux/sched.h` 的末行是 **2026-12-29** 追加的修改声明。
去掉该行注释及末尾的换行符，或对原始头文件应用一次 TB522FU 补丁，即可还原编译时使用的文件。

还原后的 SHA-256 应为 `ad6b49007793b5b7c4635435353518a628266d9aa47929620b9dc8ab58825f5b`。

## 构建和封装工具

AOSP 工具保留各自的许可声明。Kleaf 的许可文件在源码包的 `source/build/kernel/LICENSE` 和 `source/build/kernel/NOTICE`。

[mkbootimg 脚本](https://android.googlesource.com/platform/system/tools/mkbootimg/+/f5c284e8998dd8a085cf027bb518b6c2b84cf744/)的文件头包含 Apache-2.0 声明。单独指定版本的 [avbtool.py](https://android.googlesource.com/platform/external/avb/+/ba2dec4b035b0a3b61c5f8f8a74d86bcd450b1ee/avbtool.py) 保留了 Android 开源项目的 MIT 许可声明。
工具的校验值见 [package.py](../../scripts/package.py)。
