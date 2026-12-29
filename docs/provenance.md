# TB522FU source provenance and licensing

## Android kernel

The kernel is based on Google GKI build **16023396**
(`android15-6.6-2026-07_r5`). The [build manifest](../manifests/manifest_16023396.xml)
pins all 34 projects, including [Android Common Kernel at 5d4cdf2ffe45](https://android.googlesource.com/kernel/common/+/5d4cdf2ffe450963010006be4b2f07e51702995b/)
and [Kleaf at f71dbd37ecb1](https://android.googlesource.com/kernel/build/+/f71dbd37ecb1a45fadbcce80d1beeb5fb1833166/).
Use the [SHA-256 hashes](../manifests/inputs.json) to check the
[Google CI artifacts](https://ci.android.com/builds/submitted/16023396/kernel_aarch64/latest),
`sched.h`, the patch and the configuration fragment.

The kernel's [COPYING](https://android.googlesource.com/kernel/common/+/5d4cdf2ffe450963010006be4b2f07e51702995b/COPYING)
specifies GNU GPL version 2 only with the
[Linux syscall exception](https://android.googlesource.com/kernel/common/+/5d4cdf2ffe450963010006be4b2f07e51702995b/LICENSES/exceptions/Linux-syscall-note).
Individual file notices still apply. This repository's [LICENSE](../LICENSE)
contains the GPLv2 text from that kernel revision. The project's own build
scripts and kernel changes use GPL-2.0-only.

## SYSVIPC patch

[nullptr-t-oss](https://github.com/nullptr-t-oss) moved the SYSVIPC fields
into reserved space in `task_struct`. The TB522FU patch adapts the
[6/7/8 variant shipped with Droidspaces v7.6.0](https://github.com/ravindu644/Droidspaces-OSS/blob/v7.6.0/Documentation/resources/kernel-patches/GKI/below-kernel-6.12/001.GKI-below-6.12-fix_sysvipc_kabi_6_7_8.patch),
dated **2026-04-08**. Its mail header lists commit
`769a5cfdc17b98d8e0bd491d45f5651180e42196`.

The patch carries a `Signed-off-by` line and no separate license notice.
This project uses the changes under GPLv2 because the same code appears
in GPL-2.0 headers in the
[Samsung kernel](https://github.com/Kernels-by-ravindu644/samsung_kernel_a166p/commit/6d0294b19f59d700af30608087ba45155f0c9883)
and [Android 15 GKI](https://github.com/Kernels-by-ravindu644/google_kernel_GKI-6.6.118-android15.8/commit/2d3f164bd38731eeb56f0e7149d91a4fac3c96f7).
Both commits credit nullptr-t-oss as author and ravindu644 as committer.
See the [SPDX notice in the GKI header](https://github.com/Kernels-by-ravindu644/google_kernel_GKI-6.6.118-android15.8/blob/2d3f164bd38731eeb56f0e7149d91a4fac3c96f7/include/linux/sched.h#L1)
and [COPYING in the same tree](https://github.com/Kernels-by-ravindu644/google_kernel_GKI-6.6.118-android15.8/blob/2d3f164bd38731eeb56f0e7149d91a4fac3c96f7/COPYING).

### TB522FU changes by kyndexx

In the [6.6.139 scheduler header](https://android.googlesource.com/kernel/common/+/5d4cdf2ffe450963010006be4b2f07e51702995b/include/linux/sched.h),
the [TB522FU patch](../patches/tb522fu-sysvipc.patch) dated **2026-12-27**
moves `sysvsem` to KABI reserve 6 and `sysvshm` to reserves 7 and 8.
With SYSVIPC disabled, all three slots remain reserved. The adjacent
`CONFIG_RV` block is unchanged.

The [configuration fragment](../configs/tb522fu_defconfig) enables container
features and adds the public module verification certificate extracted
from the Google CI `Image` for build 16023396.

### Recovering the exact scheduler header

The archived `source/common/include/linux/sched.h` ends with a modification
notice added on **2026-12-29**. To recover the build header, omit only
that last comment line and its trailing newline, or apply the TB522FU
patch once to the pristine header.

The expected SHA-256 is
`ad6b49007793b5b7c4635435353518a628266d9aa47929620b9dc8ab58825f5b`.

## Build and packaging tools

The AOSP tools keep their own license notices. For Kleaf, see
`source/build/kernel/LICENSE` and `source/build/kernel/NOTICE` in the archive.

The [mkbootimg scripts](https://android.googlesource.com/platform/system/tools/mkbootimg/+/f5c284e8998dd8a085cf027bb518b6c2b84cf744/)
carry Apache-2.0 headers. The separately pinned
[avbtool.py](https://android.googlesource.com/platform/external/avb/+/ba2dec4b035b0a3b61c5f8f8a74d86bcd450b1ee/avbtool.py)
retains the Android Open Source Project's MIT license notice.
[package.py](../scripts/package.py) lists the tool hashes.
