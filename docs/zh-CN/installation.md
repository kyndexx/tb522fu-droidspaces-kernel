# TB522FU 内核安装指南

[English](../installation.md) · 简体中文 · [实测结果](compatibility.md) · [备份与恢复](recovery.md)

镜像使用开发密钥签名，**Bootloader 需保持解锁**。回锁后无法通过原厂[启动验证](https://android.googlesource.com/platform/external/avb/+/refs/heads/main/README.md#locked-and-unlocked-mode)。

刷写失败可能导致 Android 和 Recovery 都无法启动。刷写前先核实原厂备份，确认内核无法启动时仍能写回备份。

## 1. 核对固件版本和当前槽位

- 确认平板电量充足。系统更新期间或有待安装的更新时，暂缓刷写。
- 在电脑上安装 [Android SDK Platform-Tools](https://developer.android.com/tools/releases/platform-tools)。实测使用 fastboot 37.0.3。
- 用可靠的 USB 线连接目标平板，只连接这一台设备。开启 USB 调试并授权该电脑。
- 全程使用同一个 POSIX shell。确认未设置 `FASTBOOT_DEVICE` 和 `ANDROID_SERIAL` 环境变量。

```sh
adb -d shell getprop ro.product.model
adb -d shell getprop ro.build.version.release
adb -d shell getprop ro.build.display.id
adb -d shell getprop ro.boot.vbmeta.device_state
adb -d shell getprop ro.boot.slot_suffix
adb -d shell uname -r
adb -d shell getconf PAGE_SIZE
```

| 检查项 | 刷写前的状态 |
| --- | --- |
| 型号和 Android 版本 | 国行 TB522FU，Android 17 |
| 系统版本 | `TB522FU_CN_OPEN_USER_Q32800.1_A17_ZUXOS_2.5.10.076_ST_261103` |
| Bootloader | `unlocked` |
| 当前槽位 | `_b` |
| 原厂内核 | `6.6.139-android15-8-g5d4cdf2ffe45-ab16023396-4k` |
| 页大小 | `4096` |

记下当前槽位。**仅实测过 B 槽。** 如果当前是 A 槽、无法确认槽位或其他读数与上表不符，停止操作。不要切换槽位来满足刷写条件。

测试设备已单独修补 `init_boot`，通过 LKM 模式运行 KernelSU 3.3.2。刷入此内核不会改动 `init_boot`，也不会授予 Root 权限。

## 2. 备份原厂镜像，校验下载文件

先按[备份与恢复指南](recovery.md)完成备份和救援准备。仅使用 [v1.0.0 发布页](https://github.com/kyndexx/tb522fu-droidspaces-kernel/releases/tag/v1.0.0)的 `boot-tb522fu-6.6.139-v1.0.0.img`。确认文件大小为 100,663,296 字节，SHA-256 与发布页的校验清单一致。

进入对应版本的仓库根目录，将 `BOOT_IMG` 设为下载文件的**绝对路径**。第 4 步沿用该值。脚本会离线校验整份镜像和其中的内核。

```sh
BOOT_IMG='/absolute/path/to/boot-tb522fu-6.6.139-v1.0.0.img'
python3 -B scripts/package.py verify-release "$BOOT_IMG"
```

校验出错立即停止。不要改用裸 `Image`、64 MiB 的 Kleaf 通用镜像或自行编译的镜像。

测试设备无法临时启动镜像。执行 `fastboot boot` 时，文件传输完毕后 Bootloader 返回 `unknown command`。

## 3. 在两种 fastboot 模式下核对槽位

逐条执行命令。每次切换模式后，用 `fastboot devices` 确认只列出目标平板。

- 将每条命令中的 `SERIAL` 换成**当前模式下**核实的 USB 序列号。不要公开序列号。
- 将 `SLOT` 换成已记录的槽位字母，用小写，去掉下划线（`_b` 填 `b`）。切勿使用 `all` 或 `other`。

如有更新进行中、槽位变化、读数缺失或异常，停止操作。测试设备的另一槽无法启动，不要依赖 [A/B 自动回退](https://source.android.com/docs/core/architecture/bootloader/updating)。

### Bootloader fastboot

```sh
adb -d reboot bootloader
fastboot devices
fastboot -s SERIAL getvar is-userspace
fastboot -s SERIAL getvar product
fastboot -s SERIAL getvar unlocked
fastboot -s SERIAL getvar current-slot
fastboot -s SERIAL getvar slot-successful:SLOT
fastboot -s SERIAL getvar slot-unbootable:SLOT
fastboot -s SERIAL getvar snapshot-update-status
```

| Bootloader变量 | 预期值 |
| --- | --- |
| `is-userspace` | `no` |
| `product` | `mojito` |
| `unlocked` | `yes` |
| `current-slot` | `b`，与 Android 中记录的槽位一致 |
| `slot-successful:SLOT` | `yes` |
| `slot-unbootable:SLOT` | `no` |
| `snapshot-update-status` | `none` |

### fastbootd

第一条命令使用 Bootloader 模式下的序列号。进入[用户空间 fastbootd](https://source.android.com/docs/core/architecture/bootloader/fastbootd) 后重新核对 USB 序列号。产品名会从 `mojito` 变为 `TB522FU`。

```sh
fastboot -s SERIAL reboot fastboot
fastboot devices
fastboot -s SERIAL getvar is-userspace
fastboot -s SERIAL getvar product
fastboot -s SERIAL getvar unlocked
fastboot -s SERIAL getvar current-slot
fastboot -s SERIAL getvar snapshot-update-status
fastboot -s SERIAL getvar slot-successful:SLOT
fastboot -s SERIAL getvar slot-unbootable:SLOT
fastboot -s SERIAL getvar has-slot:boot
fastboot -s SERIAL getvar is-logical:boot_SLOT
fastboot -s SERIAL getvar partition-type:boot_SLOT
fastboot -s SERIAL getvar partition-size:boot_SLOT
```

| fastbootd 变量 | 预期值 |
| --- | --- |
| `is-userspace` | `yes` |
| `product` | `TB522FU` |
| `unlocked` | `yes` |
| `current-slot` | 仍为 `b` |
| `snapshot-update-status` | `none` |
| `slot-successful:SLOT` | 见下方说明 |
| `slot-unbootable:SLOT` | `no` |
| `has-slot:boot` | `yes` |
| `is-logical:boot_SLOT` | `no` |
| `partition-type:boot_SLOT` | `raw` |
| `partition-size:boot_SLOT` | `0x6000000`（96 MiB） |

测试设备在刷写前就出现了 `slot-successful` 读数差异。Bootloader 显示 `yes`，fastbootd 显示 `no`。遇到这种情况，先返回 Bootloader 确认原读数未变，再进入 fastbootd。如有疑问，先停止操作，复核两种模式的读数。

## 4. 只写当前槽的 boot 分区

所有检查通过后，仅在 fastbootd 中刷写。设备、终端或文件如有变化，从第 1 步重新核对。

将 `SERIAL` 和 `SLOT` 换成 fastbootd 下核实的序列号和槽位字母。[指定槽位](https://android.googlesource.com/platform/system/core/+/refs/heads/main/fastboot/fastboot.cpp#1386)后，命令只写一个 `boot` 分区。不要改动 `init_boot`、`vbmeta`、验证设置、用户数据和分区表。

将下面两行作为一条命令执行，写入前会再次校验同一份镜像。

```sh
python3 -B scripts/package.py verify-release "$BOOT_IMG" &&
    fastboot -s SERIAL --slot=SLOT flash boot "$BOOT_IMG"
```

确认目标分区为 `boot_b`，发送和写入均显示 `OKAY`，退出码为 0。如有警告、断连、超时或结果不明确，**不要重试或重启**，按[恢复指南](recovery.md)处理。

写入成功后，返回 Bootloader 复核槽位。

1. 使用 fastbootd 的序列号执行 `fastboot -s SERIAL reboot bootloader`。
2. 运行 `fastboot devices`，使用当前序列号复核第 3 步的 Bootloader 读数。
3. 确认当前槽位未变且仍可启动，再执行 `fastboot -s SERIAL reboot`。

## 5. 验证 Android

首次进入 Android 后执行以下检查，正常重启一次后再查一遍。

```sh
adb -d shell getprop sys.boot_completed
adb -d shell getprop ro.boot.slot_suffix
adb -d shell uname -r
adb -d shell getenforce
```

| 检查项 | 两次启动的预期值 |
| --- | --- |
| 启动完成 | `1` |
| 当前槽位 | `_b`，与刷写前一致 |
| 内核版本 | `6.6.139-android15-8-g5d4cdf2ffe45-dirty-4k` |
| SELinux | `Enforcing` |

另行检查个人文件、Wi-Fi、KernelSU 和 Droidspaces。

测试设备两次均正常进入 Android。刷写后未回读整个分区。
