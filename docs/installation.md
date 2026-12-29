# TB522FU kernel installation

English · [简体中文](zh-CN/installation.md) · [Test results](compatibility.md) · [Backup and recovery](recovery.md)

**Requires an unlocked bootloader. Keep it unlocked while this image is
installed.** Lenovo's boot chain does not trust the development key used
to sign this image. See [Android Verified Boot](https://android.googlesource.com/platform/external/avb/+/refs/heads/main/README.md#locked-and-unlocked-mode).

A failed flash can prevent both Android and Recovery from starting.
Before flashing, verify the stock backup and confirm you can restore it
without a working kernel.

## 1. Check the firmware and active slot

- Charge the tablet. Stop if an update is pending or in progress.
- Install [Android SDK Platform-Tools](https://developer.android.com/tools/releases/platform-tools)
  on the computer. The test used fastboot 37.0.3.
- Connect only the target tablet with a reliable USB cable. Enable USB
  debugging and authorize the computer.
- Use the same POSIX shell throughout. Leave `FASTBOOT_DEVICE` and
  `ANDROID_SERIAL` unset.

```sh
adb -d shell getprop ro.product.model
adb -d shell getprop ro.build.version.release
adb -d shell getprop ro.build.display.id
adb -d shell getprop ro.boot.vbmeta.device_state
adb -d shell getprop ro.boot.slot_suffix
adb -d shell uname -r
adb -d shell getconf PAGE_SIZE
```

| Check | Before flashing |
| --- | --- |
| Model and Android version | TB522FU, China, Android 17 |
| Build | `TB522FU_CN_OPEN_USER_Q32800.1_A17_ZUXOS_2.5.10.076_ST_261103` |
| Bootloader | `unlocked` |
| Active slot | `_b` |
| Stock kernel | `6.6.139-android15-8-g5d4cdf2ffe45-ab16023396-4k` |
| Page size | `4096` |

Record the active slot. **Only slot B was tested.** Stop if the slot is
A or unknown, or if any other value differs. Do not switch slots to
match the table.

The test device already ran KernelSU 3.3.2 in LKM mode via a separately
patched `init_boot`. Flashing this kernel leaves `init_boot` unchanged
and does not grant root.

## 2. Back up the stock image and verify the download

Complete the [backup and recovery preparations](recovery.md).
Use only `boot-tb522fu-6.6.139-v1.0.0.img` from the
[v1.0.0 release](https://github.com/kyndexx/tb522fu-droidspaces-kernel/releases/tag/v1.0.0).
Check the size (100,663,296 bytes) and compare the SHA-256 with the
release checksums.

From the matching project root, set `BOOT_IMG` to the **absolute path**
of the download. Keep this value for step 4. The script verifies the
complete image and embedded kernel offline.

```sh
BOOT_IMG='/absolute/path/to/boot-tb522fu-6.6.139-v1.0.0.img'
python3 -B scripts/package.py verify-release "$BOOT_IMG"
```

Stop on any error. Do not substitute a raw `Image`, a 64 MiB Kleaf image
or a local rebuild.

Temporary boot was unavailable on the test device. The bootloader
returned `unknown command` for `fastboot boot` after the transfer.

## 3. Verify the slot in both fastboot modes

Run each command separately. After every mode change, check that
`fastboot devices` lists only the target tablet.

- Replace `SERIAL` in each command with the USB serial verified in the
  **current mode**. Keep the serial private.
- Replace `SLOT` with the recorded lowercase slot letter without the
  underscore (`_b` becomes `b`). Never use `all` or `other`.

Stop if an update is in progress, the slot changes or any result is
missing or unexpected. The other slot on the test device was unbootable.
Do not rely on [A/B fallback](https://source.android.com/docs/core/architecture/bootloader/updating).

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

| Bootloader variable | Expected value |
| --- | --- |
| `is-userspace` | `no` |
| `product` | `mojito` |
| `unlocked` | `yes` |
| `current-slot` | `b`, matching the slot recorded in Android |
| `slot-successful:SLOT` | `yes` |
| `slot-unbootable:SLOT` | `no` |
| `snapshot-update-status` | `none` |

### fastbootd

Use the bootloader serial for the first command. Check the USB serial
again in [userspace fastbootd](https://source.android.com/docs/core/architecture/bootloader/fastbootd).
The product name changes from `mojito` to `TB522FU`.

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

| fastbootd variable | Expected value |
| --- | --- |
| `is-userspace` | `yes` |
| `product` | `TB522FU` |
| `unlocked` | `yes` |
| `current-slot` | `b`, unchanged |
| `snapshot-update-status` | `none` |
| `slot-successful:SLOT` | See the note below |
| `slot-unbootable:SLOT` | `no` |
| `has-slot:boot` | `yes` |
| `is-logical:boot_SLOT` | `no` |
| `partition-type:boot_SLOT` | `raw` |
| `partition-size:boot_SLOT` | `0x6000000` (96 MiB) |

On the test device, `slot-successful` read `yes` in the bootloader
and `no` in fastbootd before flashing. If the readings differ, return to
the bootloader and confirm the original values before entering fastbootd
again. If in doubt, stop and recheck both modes.

## 4. Flash the active boot partition

Flash only in fastbootd after all checks pass. If the device, shell or
file has changed, start again at step 1.

Use the `SERIAL` and `SLOT` verified in fastbootd.
[Explicit slot selection](https://android.googlesource.com/platform/system/core/+/refs/heads/main/fastboot/fastboot.cpp#1386)
limits the write to one `boot` partition. Leave `init_boot`, `vbmeta`,
verification settings, user data and the partition table unchanged.

Run both lines as one command to verify the same image immediately
before writing.

```sh
python3 -B scripts/package.py verify-release "$BOOT_IMG" &&
    fastboot -s SERIAL --slot=SLOT flash boot "$BOOT_IMG"
```

Confirm the target is `boot_b`, both sending and writing report `OKAY`
and the exit status is 0. On a warning, disconnect, timeout or unclear
result, **do not retry or reboot**. Follow the [recovery guide](recovery.md).

After a successful write, check the slot in the bootloader.

1. Run `fastboot -s SERIAL reboot bootloader` with the fastbootd serial.
2. Run `fastboot devices` again. Use the current bootloader serial to
   repeat the bootloader checks in step 3.
3. Confirm the same slot is still active and bootable. Then run
   `fastboot -s SERIAL reboot`.

## 5. Verify Android

Run these checks after the first boot and again after a normal restart.

```sh
adb -d shell getprop sys.boot_completed
adb -d shell getprop ro.boot.slot_suffix
adb -d shell uname -r
adb -d shell getenforce
```

| Check | Expected on both boots |
| --- | --- |
| Boot completed | `1` |
| Active slot | `_b`, unchanged |
| Kernel | `6.6.139-android15-8-g5d4cdf2ffe45-dirty-4k` |
| SELinux | `Enforcing` |

Check personal files, Wi-Fi, KernelSU and Droidspaces separately.

The test device completed both boots. The test did not include a full
partition readback.
