# TB522FU compatibility

English · [简体中文](zh-CN/compatibility.md) · [Installation](installation.md) · [Backup and recovery](recovery.md)

## Test results

Droidspaces 7.6.0 passed its requirements check. Both Fedora 45 ARM64
containers, one minimal and one with KDE, ran systemd and used IPv4 NAT.

| Feature | Result |
| --- | --- |
| Android | Both the initial boot and a normal reboot succeeded. SELinux stayed in `Enforcing` mode, Wi-Fi acquired an IPv4 address and all 493 loaded modules were `Live`. |
| Containers | PID, IPC and network namespaces, devtmpfs, ext4, loop, cgroup v2, veth, bridge and OverlayFS were available. |
| Fedora | Both containers ran systemd as PID 1. HTTPS requests to Fedora mirrors returned HTTP 200. A test file in the minimal container survived both a container restart and a tablet reboot. |
| Desktop | Anland 5.24 displayed a KDE Plasma 6.8.4 Wayland session. The application menu and Fcitx5 Pinyin input worked. |
| Graphics | KWin used OpenGL ES compositing on the Adreno 830 with Freedreno. Under Xwayland, `glxinfo -B` reported direct rendering and hardware acceleration. |

The desktop tests used separately installed builds of KWin, Xwayland and
Mesa 27.0.0-devel adapted for this environment.

## Known issues

- **Containers.** User namespaces (`USER_NS`), ID-mapped bind mounts, macvlan,
  IPv6 NAT, CPU limits and process-count limits are unavailable.
- **Desktop services.** The startup conditions for systemd-networkd and
  systemd-udevd were unmet. rtkit and UPower reported permission errors.
  The startup sound service failed. Audio testing used a silent stream only.
- **Vulkan.** Mesa logged device discovery warnings. `vulkaninfo` listed
  Turnip. Vulkan applications remain untested.

## Test environment

| Component | Version or setting |
| --- | --- |
| Device | Lenovo Legion Y900 13, China (TB522FU, SM8750P), unlocked bootloader, slot B |
| Firmware | Android 17, `TB522FU_CN_OPEN_USER_Q32800.1_A17_ZUXOS_2.5.10.076_ST_261103` |
| Kernel | `6.6.139-android15-8-g5d4cdf2ffe45-dirty-4k`, 4 KiB pages |
| Boot image | 96 MiB, v4 header, empty ramdisk, development keys |
| Root | KernelSU 3.3.2 LKM via a separately patched `init_boot` |
| Backend | Droidspaces 7.6.0, Daemon mode |

The `android15` suffix identifies the GKI branch. Other firmware, slots,
backend modes and OTA updates remain untested. Tests did not cover long
suspend sessions or all touch gestures. The 9008 recovery rehearsal covered
partition reads only, with no rollback.

## Kernel ABI

Both the stock rebuild and the patched kernel matched all 9,628 rows of
the exported symbol table from Google GKI build 16023396, including CRCs.

The BTF comparison covered 10 structures. Only `task_struct` gained visible
members. Both fit into reserved slots 6–8, keeping the structure at 4,800 bytes.

| Member | Offset (bytes) | Size (bytes) |
| --- | ---: | ---: |
| `sysvsem` | 3,616 | 8 |
| `sysvshm` | 3,624 | 16 |

## Checksums

The running config matched the image on both boots on December 27, 2026.
The checksums below cover the files before flashing. The test did not
include a full partition readback. See the [build guide](source.md) for
offline verification.

| File | SHA-256 |
| --- | --- |
| Boot image | `71663c22cf610b0e3704b425525aac5717040a7dd4881be58621577eaa68d132` |
| Embedded kernel `Image` | `420f6cd636ed3050e529b56689bdebfa1cdd40dd018135a8a9f042628a8a42ce` |
| [Kernel config](../configs/tested.config) | `0088d7d48dd562af143205a7ae5b2766c70672c34409822bfd1de6392219e532` |
