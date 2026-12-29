# TB522FU kernel source for v1.0.0

The 96 MiB boot image uses development keys and was tested on the Chinese
edition of the Lenovo Legion Y900 13 (TB522FU).

| v1.0.0 file | SHA-256 |
| --- | --- |
| Boot image | `71663c22cf610b0e3704b425525aac5717040a7dd4881be58621577eaa68d132` |
| Embedded kernel (uncompressed `Image`) | `420f6cd636ed3050e529b56689bdebfa1cdd40dd018135a8a9f042628a8a42ce` |

To check both hashes offline, run
`python3 -B scripts/package.py verify-release PATH_TO_BOOT_IMG`
with the path to the downloaded image.

## Kernel tree and source archive

Browse the [source branch](https://github.com/kyndexx/tb522fu-droidspaces-kernel/tree/source) or review the [TB522FU changes](https://github.com/kyndexx/tb522fu-droidspaces-kernel/commit/7c908b88745dec9ae221d54d6b75cbccca7bc503) against Google GKI 6.6.139.
The branch root matches the `source/` directory in
[kernel-source-v1.0.0.tar.xz](https://github.com/kyndexx/tb522fu-droidspaces-kernel/releases/download/v1.0.0/kernel-source-v1.0.0.tar.xz).
Unpack the archive on a case-sensitive Linux filesystem. GitHub’s automatic
archives for the `v1.0.0` tag contain the build recipe only.

The published tree already includes the SYSVIPC patch. The build scripts
sync a separate tree in `work/src/` and apply the patch there when building
the device kernel.

| Path under `source/` | Contents |
| --- | --- |
| `common/` | Patched Android Common Kernel, interface headers, Kbuild, Kconfig, licenses and the public certificate for verifying kernel modules |
| `tb522fu/` | Device configuration fragment and its Bazel rule |
| `build/kernel/`, `build/bazel_common_rules/`, `kernel/configs/` | Android build rules and configuration, with four symlinks from the manifest |
| `tools/mkbootimg/` | Four scripts for packaging the boot image |
| `avb/avbtool.py` | AOSP avbtool 1.4.0 for the outer AVB footer |

`configs/tested.config` at the archive root contains the full configuration
from the tested image. See `docs/provenance.md` for the dated comment in
`sched.h` and how to recover the header used for compilation. The Kleaf
symlinks `sysroot` and `cxx_extractor` point to prebuilt tools available
only in the synced `work/src/` tree.

The archive omits two unrelated test files, the x86 SGX self-test key
`tools/testing/selftests/sgx/sign_key.pem` and the perf executable
`tools/perf/tests/pe-file.exe`. It contains no device dumps or private signing keys.

## Building from the pinned inputs

Use an x86_64 Linux host with network access, Bash, Git, Python 3.10 or
later, Android Repo and OpenSSL. See the [AOSP build guide](https://source.android.com/docs/setup/build/building-kernels).

Run the commands below from the root of the `main` branch or the extracted
archive. Replace `pair` with `candidate` to build only the patched kernel.

```sh
python3 -B scripts/prepare.py --fetch
python3 -B scripts/sync.py
bash scripts/build.sh pair
```

1. `prepare.py` verifies the Google CI build 16023396 inputs and extracts
   the stock configuration and public X.509 certificate.
2. `sync.py` checks out the 34 pinned projects in `work/src/`, including
   host dependencies, Clang r510928, avbtool 1.3.0 for GKI signatures and
   the Git metadata for Kleaf version stamping.
3. `build.sh pair` builds the stock kernel (`baseline`) and the patched
   kernel (`candidate`) with `--config=stamp --lto=none`. The candidate
   build applies the patch once to a clean tree and reverts all temporary
   changes on exit.

`work/out/<mode>/comparison.json` reports the symbol table, configuration
and selected BTF layout checks. The uncompressed `Image` must contain the
full `.BTF` section from `vmlinux`. Move the output directory aside before
rebuilding to keep each build's files together.

The scripts were added after the v1.0.0 build. They passed the input and
patch checks. A full rebuild and signing run remains unverified.

## Packaging a development image

Store two distinct RSA-4096 private keys outside the workspace in local
PEM files owned by the build user with mode `0600`. Set `GKI_KEY` to the
inner signing key path and `BOOT_KEY` to the outer signing key path.

```sh
python3 -B scripts/package.py build --gki-key "$GKI_KEY" --boot-key "$BOOT_KEY"
```

From the release archive, add `--avbtool source/avb/avbtool.py` to use the
bundled outer signing tool. The script checks the candidate `Image` against
`vmlinux` and the symbol table in the same directory, then signs and
verifies `work/out/tb522fu/boot.img`.

Local builds use different keys and salts and may differ in metadata.
Test each new image separately.

The v1.0.0 test used standard fastboot with one manually selected boot
partition and no custom installer. **Keep the bootloader unlocked while
a development image is installed. Never flash a generic Kleaf boot image
or the raw `Image`.**

## Assembling the source archive

After `prepare.py --fetch`, run `python3 -B scripts/source.py --fetch` to
create `work/kernel-source-v1.0.0.tar.xz`. The script packages only the
listed project files, public certificate, pinned upstream Git objects and
verified packaging tools. No device, signing keys, compiled image or full
toolchain checkout are required.
