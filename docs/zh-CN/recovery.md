# TB522FU 原厂内核备份与恢复

[English](../recovery.md) · 简体中文 · [安装指南](installation.md) · [实测结果](compatibility.md)

TB522FU 的原厂 A/B Recovery 镜像没有独立内核。`boot` 分区损坏时，Recovery 和 fastbootd 都可能无法启动。刷写前先核实原厂备份，确认在这种情况下仍能写回备份。详见 [AOSP 的 Recovery 布局说明](https://source.android.com/docs/core/architecture/partitions/generic-boot)。

## 备份当前槽位

1. 将个人文件和应用数据备份到电脑或其他设备。写回 `boot` 无法恢复这些数据。
2. 按[安装指南](installation.md)检查系统，记录完整固件版本、当前槽位、原厂内核版本和已有的 Root 配置。
3. 使用适用于本机的可靠备份工具，保存当前槽原厂 `boot` 的**完整原始分区镜像**。同版原厂 `init_boot` 和可用的修补版也要分别保存。仅使用本机备份，发布包不含这些文件。
4. 在 `boot` 仍为原厂状态时，再独立读取一次该分区。确认备份大小为 100,663,296 字节，SHA-256 与第二次读取的结果一致。

在 Linux 上，将 `STOCK_BOOT` 设为备份文件的**绝对路径**。

```sh
STOCK_BOOT='/absolute/path/to/STOCK_BOOT.img'
wc -c < "$STOCK_BOOT"
sha256sum "$STOCK_BOOT"
```

将备份和 SHA-256 保存在电脑上，对照本机同版固件的可信原始记录或厂商文件核实来源。即使两次读取结果一致，也可能是同一份修改过的内核。若曾修改 `boot`，须确认已恢复原厂状态。

## 恢复测试

| 模式 | 实测结果 |
| --- | --- |
| 原厂 Recovery | 原厂内核正常工作时，通过实体键进入 Recovery 并选择了 **Enter fastboot**。 |
| 高通 9008（EDL） | 电脑可读取分区表和启动分区，并让平板重启回 Android。 |

EDL 测试全程只读。刷入开发镜像后，未实际回刷原厂镜像。发布包不含 EDL 加载程序或应急刷写工具。

## 故障处理

| 当前情况 | 处理方式 |
| --- | --- |
| 写入失败、中断或结果不明确 | 保持供电，留在当前模式。私下保存报错，不要重试或强制重启。 |
| 无法进入 Recovery、只能进入 Bootloader fastboot，或槽位、固件、分区布局有变化 | 停止操作。使用已针对本机及当前状态验证过的独立救援方案，或联系专业维修人员。 |
| 仅更换了内核，fastbootd 仍可用 | 按下方步骤只恢复原来的 `boot` 分区。 |

不要通过切槽、清除数据、修改 `vbmeta`、关闭验证或回锁来排障。

## 恢复原厂 boot 分区

仅限原设备，Bootloader 必须仍处于解锁状态。固件、当前槽位和 `init_boot` 均须保持不变。

1. 在 Android 下执行 `adb -d reboot fastboot`。如已进入原厂 Recovery，且菜单中有 **Enter fastboot**，选择该项。
2. 确认未设置 `FASTBOOT_DEVICE` 和 `ANDROID_SERIAL`。运行 `fastboot devices`，核实 USB 只连接了目标平板。
3. 将 `SERIAL` 换成当前 fastbootd 下的 USB 序列号。不要公开序列号。将 `SLOT` 换成原槽位的小写字母，去掉下划线。
4. 重做[安装指南中的 fastbootd 检查](installation.md)。核对原槽位、解锁状态、`is-userspace=yes`、产品名、分区布局和 `snapshot-update-status=none`。任何一项不符或无法确认都要停止。
5. 在同一个终端里重新执行上面的 `STOCK_BOOT` 赋值和校验命令。文件大小和 SHA-256 都与原记录一致后再继续。

```sh
fastboot -s SERIAL --slot=SLOT flash boot "$STOCK_BOOT"
```

确认目标分区名正确，发送和写入均显示 `OKAY`，退出码为 0。写入成功应答不能代替完整回读。结果不明确时，留在 fastbootd，按上表处理。

确认写入成功后，执行 `fastboot -s SERIAL reboot`。核对原 Android 系统版本、当前槽位、原厂内核版本和 SELinux 状态，确认个人数据可正常访问。恢复 `boot` 会保留之前对 `init_boot` 所做的 Root 修改。

## 固件更新

未验证 OTA 兼容性。更新可能切换当前槽位或替换内核。若修改过系统，升级前先查阅厂商的原厂恢复和升级说明。

不要跨固件版本复用此镜像或旧备份。再次更换内核前，先核实新系统版本并重新备份。
