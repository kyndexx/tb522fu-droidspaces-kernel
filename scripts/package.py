#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Check the tested TB522FU boot image or package a separate development build.

verify-release needs only the downloaded file and Python. The build command
requires x86_64 Linux, OpenSSL and two independent local RSA-4096 PEM keys.
Signing a new build changes its identity. This script never flashes a device.
"""

import argparse
import base64
import hashlib
import json
import os
from pathlib import Path
import platform
import struct
import subprocess
import sys
import tempfile
from urllib.request import urlopen


ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / "work"
PARTITION = 100_663_296
ROLLBACK = 1749081600
RELEASE = "6.6.139-android15-8-g5d4cdf2ffe45-dirty-4k"
ALGORITHM = "SHA256_RSA4096"
BOOT_SHA256 = "71663c22cf610b0e3704b425525aac5717040a7dd4881be58621577eaa68d132"
IMAGE_SHA256 = "420f6cd636ed3050e529b56689bdebfa1cdd40dd018135a8a9f042628a8a42ce"
GKI_PROPS = {"ARCH": "arm64", "BRANCH": "", "KERNEL_RELEASE": RELEASE}
# These values belong to the boot baseline, independent of the Android 17 system.
BOOT_PROPS = {
    "com.android.build.boot.os_version": "15",
    "com.android.build.boot.fingerprint": "droidspaces/TB522FU/TB522FU:15/DS.16023396/1:userdebug/dev-keys",
    "com.android.build.boot.security_patch": "2025-06-05",
}

# From manifest_16023396.xml, with avbtool 1.3.0 for the two GKI certificates.
MKBOOTIMG = {
    "mkbootimg.py": "37d84b3d162e0bc62e36c1f4e1c63c85ea0caa9f29be023eb2f8efe006ad948c",
    "unpack_bootimg.py": "a9d260978a63bd06a24b6347e7dee8a28ff96639793caea15dff6aa491316308",
    "gki/generate_gki_certificate.py": "6ee0b2e3c3323ae8fccf326bf9a526451eac977005efabf7d129b3063bcfb945",
    "gki/certify_bootimg.py": "e6cba3f8b543418a609f02bea7c334fe48343961be1f9d92c640b47a39486054",
}
GKI_AVB_SHA256 = "5e9ee96bd2f7dfce57356960f7406cfbeb53d40947b65cc831aafc85b27782b8"
# The outer boot footer and all verification use AOSP avbtool 1.4.0.
AVB_URL = ("https://android.googlesource.com/platform/external/avb/+/"
           "ba2dec4b035b0a3b61c5f8f8a74d86bcd450b1ee/avbtool.py?format=TEXT")
AVB_SHA256 = "1aa6f2b462aa67aa3fdf488bee83ab517de8ad9d8228c7b45c35267ab2cf6781"


def check(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def verify_release(path):
    check(path.is_file() and path.stat().st_size == PARTITION, "Expected a 96 MiB boot image")
    data = path.read_bytes()
    check(digest(data) == BOOT_SHA256, "Boot SHA-256 differs from the tested v1.0.0 image")
    size = struct.unpack_from("<I", data, 8)[0]
    check(digest(data[4096:4096 + size]) == IMAGE_SHA256, "Unexpected embedded kernel")
    print("Matched the tested v1.0.0 boot image and embedded kernel")
    print("boot.img SHA-256", BOOT_SHA256)
    print("Image    SHA-256", IMAGE_SHA256)


def prepare_tools(work, tree, avbtool):
    # Run the pinned files from a clean directory, including Python imports.
    (work / "gki").mkdir()
    (work / "gki/__init__.py").touch()
    for name, expected in MKBOOTIMG.items():
        data = (tree / "tools/mkbootimg" / name).read_bytes()
        check(digest(data) == expected, "Changed packaging input " + name)
        (work / name).write_bytes(data)
    inner = tree / "prebuilts/kernel-build-tools/linux-x86/bin/avbtool"
    check(digest(inner.read_bytes()) == GKI_AVB_SHA256, "Unexpected GKI avbtool")
    (work / "bin").mkdir()
    (work / "bin/avbtool").symlink_to(inner)
    if avbtool is None:
        with urlopen(AVB_URL, timeout=60) as response:
            data = base64.b64decode(response.read())
    else:
        data = avbtool.read_bytes()
    check(digest(data) == AVB_SHA256, "Unexpected outer avbtool.py")
    (work / "avbtool.py").write_bytes(data)
    os.environ["PATH"] = str(work / "bin") + ":/usr/bin:/bin"
    os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
    os.environ.pop("AVB_INVOCATION_LOGFILE", None)
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(work))


def protected_key(path, tree):
    check(path.is_file() and not path.is_symlink(), "Expected a regular development key")
    path = path.resolve(strict=True)
    check(ROOT not in path.parents and tree not in path.parents,
          "Keep development keys outside the project and source tree")
    stat = path.stat()
    check(stat.st_uid == os.getuid() and stat.st_mode & 0o077 == 0 and stat.st_nlink == 1,
          "Use a private, user-owned development key with mode 0600 and no other links")
    return path


def properties(mapping):
    return [arg for key, value in mapping.items() for arg in ("--prop", f"{key}:{value}")]


def avb(work, *args):
    subprocess.run([sys.executable, "-B", work / "avbtool.py", *args],
                   check=True, stdout=subprocess.DEVNULL)


def sign(work, image, inner, outer):
    from gki.certify_bootimg import add_certificate
    boot = work / "boot.img"
    subprocess.run([sys.executable, "-B", work / "mkbootimg.py", "--header_version", "4",
                    "--kernel", image, "--output", boot], check=True)
    add_certificate(str(boot), ALGORITHM, str(inner), properties(GKI_PROPS))
    avb(work, "add_hash_footer", "--image", boot, "--partition_size", str(PARTITION),
        "--partition_name", "boot", "--hash_algorithm", "sha256", "--algorithm", ALGORITHM,
        "--key", outer, "--rollback_index", str(ROLLBACK), "--rollback_index_location", "0",
        *properties(BOOT_PROPS))
    return boot


def verify_build(work, boot, image, inner, outer):
    import avbtool
    data = boot.read_bytes()
    size = len(image)
    header = struct.pack("<8s9I", b"ANDROID!", size, 0, 0, 1584, 0, 0, 0, 0, 4)
    check(len(data) == PARTITION and data[:4096] == header.ljust(4096, b"\0"),
          "Unexpected boot v4 header or partition size")
    end = (4096 + size + 4095) & ~4095
    check(data[4096:4096 + size] == image and not any(data[4096 + size:end]),
          "Kernel or alignment padding differs")
    footer = avbtool.AvbFooter(data[-64:])
    check(footer.original_image_size == footer.vbmeta_offset == end + 16384, "Invalid GKI area")
    # avbtool resolves the hash targets relative to each detached certificate.
    (work / "generic_kernel.img").write_bytes(image)
    pos = end
    keys = {}
    for name, target, length, key, props in (
        ("gki_boot", "boot", end, inner, GKI_PROPS),
        ("gki_kernel", "generic_kernel", size, inner, GKI_PROPS),
        ("outer", "boot", footer.original_image_size, outer, BOOT_PROPS),
    ):
        if name == "outer":
            check(pos <= footer.vbmeta_offset and not any(data[pos:footer.vbmeta_offset]), "GKI padding")
            pos = footer.vbmeta_offset
        meta = avbtool.AvbVBMetaHeader(data[pos:pos + 256])
        aux = pos + 256 + meta.authentication_data_block_size
        stop = aux + meta.auxiliary_data_block_size
        check(meta.algorithm_type == 2 and meta.flags == meta.rollback_index_location == 0
              and meta.rollback_index == (ROLLBACK if name == "outer" else 0), "AVB metadata")
        start = aux + meta.descriptors_offset
        descriptors = avbtool.parse_descriptors(data[start:start + meta.descriptors_size])
        hashes = [d for d in descriptors if isinstance(d, avbtool.AvbHashDescriptor)]
        check(len(hashes) == 1 and hashes[0].partition_name == target and hashes[0].image_size == length
              and hashes[0].hash_algorithm == "sha256" and len(hashes[0].digest) == 32
              and hashes[0].flags == 0, "Unexpected hash target")
        actual = {d.key: d.value.decode() for d in descriptors if isinstance(d, avbtool.AvbPropertyDescriptor)}
        check(actual == props and len(descriptors) == 1 + len(props), "Unexpected boot properties")
        start = aux + meta.public_key_offset
        keys[name] = digest(data[start:start + meta.public_key_size])
        if name == "outer":
            check(stop - pos == footer.vbmeta_size and not any(data[stop:-64]), "AVB footer or padding")
            path = boot
        else:
            path = work / (name + ".img")
            path.write_bytes(data[pos:stop])
        avb(work, "verify_image", "--image", path, "--key", key)
        pos = stop
    check(keys["gki_boot"] == keys["gki_kernel"] != keys["outer"], "Expected separate GKI and boot keys")
    return dict(sha256=digest(data), bytes=len(data), image_sha256=digest(image), image_bytes=size,
                algorithm=ALGORITHM, verified_public_key_sha256=keys, device_tested=False)


def build(args):
    check(sys.platform == "linux" and platform.machine() == "x86_64", "Use an x86_64 Linux build host")
    os.umask(0o077)
    tree = args.tree.resolve(strict=True)
    inner = protected_key(args.gki_key, tree)
    outer = protected_key(args.boot_key, tree)
    check(inner != outer, "Use two distinct development keys")
    check(args.image.is_file() and args.image.stat().st_size < PARTITION, "Expected a raw arm64 Image")
    image = args.image.read_bytes()
    check(image[56:60] == b"ARM\x64" and b"Linux version " + RELEASE.encode() + b" " in image,
          "Expected an uncompressed arm64 Image for " + RELEASE)
    from compare import compare
    compare(args.image.parent, True, image=image)
    # Create the output directory exclusively and publish only verified output.
    out = args.out.absolute()
    out.mkdir(parents=True, exist_ok=False)
    try:
        with tempfile.TemporaryDirectory(dir=out) as tmp:
            work = Path(tmp)
            prepare_tools(work, tree, args.avbtool)
            checked_image = work / "Image"
            checked_image.write_bytes(image)
            boot = sign(work, checked_image, inner, outer)
            result = verify_build(work, boot, image, inner, outer)
            (work / "layout.json").write_text(json.dumps(result, indent=2) + "\n")
            (work / "layout.json").rename(out / "layout.json")
            boot.rename(out / "boot.img")
    except BaseException:
        if not any(out.iterdir()):
            out.rmdir()
        raise
    print("Verified development boot.img SHA-256", result["sha256"])
    print("This new image has no device test results.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    verify = commands.add_parser("verify-release", help="Compare the exact v1.0.0 hashes offline")
    verify.add_argument("boot", type=Path)
    pack = commands.add_parser("build", help="Sign and check a new development image")
    pack.add_argument("--gki-key", required=True, type=Path, help="Private GKI test key outside the project")
    pack.add_argument("--boot-key", required=True, type=Path, help="Separate private AVB test key")
    pack.add_argument("--tree", type=Path, default=WORK / "src", help="Synced manifest tree (work/src)")
    pack.add_argument("--image", type=Path, default=WORK / "out/candidate/Image",
                      help="Candidate Image next to its vmlinux and symbol table in the Kleaf dist")
    pack.add_argument("--out", type=Path, default=WORK / "out/tb522fu",
                      help="New output directory (work/out/tb522fu)")
    pack.add_argument("--avbtool", type=Path, help="Use a local copy of the pinned outer avbtool.py offline")
    args = parser.parse_args()
    try:
        if args.command == "verify-release":
            verify_release(args.boot)
        else:
            build(args)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    except subprocess.CalledProcessError as exc:
        parser.error(f"Packaging tool failed with status {exc.returncode}")


if __name__ == "__main__":
    main()
