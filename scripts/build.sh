#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
# Use a dedicated x86_64 Linux workspace after prepare.py --fetch and sync.py.
set -euo pipefail
root="$(cd "$(dirname "$0")/.." && pwd)"
mode="${1:-candidate}"
case "$mode" in
    pair)
        bash "$root/scripts/build.sh" baseline
        exec bash "$root/scripts/build.sh" candidate
        ;;
    baseline|candidate) ;;
    *) echo "Usage: bash scripts/build.sh [candidate|baseline|pair]" >&2; exit 2 ;;
esac
[[ $(uname -s) == Linux && $(uname -m) == x86_64 ]] || { echo "Linux x86_64 required" >&2; exit 1; }
out="$root/work/out/$mode"
[[ ! -e "$out" && ! -L "$out" ]] || { echo "Preserve existing $out before rebuilding" >&2; exit 1; }

python3 -B "$root/scripts/prepare.py" --tree
cd "$root/work/src"
flags=(--config=stamp --lto=none)
if [[ "$mode" == candidate ]]; then
    patch="$root/patches/tb522fu-sysvipc.patch"
    cert="common/certs/stock-gki-module.pem"
    [[ ! -e "$cert" && ! -L "$cert" ]] || { echo "Existing certificate at $cert" >&2; exit 1; }
    git -C common apply --check "$patch"
    mkdir tb522fu
    applied=0
    cleanup_candidate() {
        if [[ "$applied" == 1 ]]; then git -C common apply --reverse "$patch"; fi
        rm -f -- "$cert" tb522fu/tb522fu_defconfig tb522fu/BUILD.bazel
        rmdir tb522fu
    }
    trap cleanup_candidate EXIT
    cp "$root/work/ci/stock-gki-module.pem" "$cert"
    cp "$root/configs/tb522fu_defconfig" tb522fu/
    printf '%s\n' 'exports_files(["tb522fu_defconfig"])' >tb522fu/BUILD.bazel
    git -C common apply "$patch"
    applied=1
    flags+=(--defconfig_fragment=//tb522fu:tb522fu_defconfig)
fi
tools/bazel run "${flags[@]}" //common:kernel_aarch64_dist -- --destdir="$out"
report="$(python3 -B "$root/scripts/compare.py" "$mode")"
printf '%s\n' "$report" | tee "$out/comparison.json"
echo "Verified $mode outputs in $out. The generic Kleaf boot image is unsuitable for this device."
