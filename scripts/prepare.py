#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Check the pinned TB522FU inputs. Only --fetch accesses the network."""

import argparse
import base64
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import textwrap
from urllib.request import Request, urlopen
import xml.etree.ElementTree as ET
import zlib


ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "work/ci"
TREE = ROOT / "work/src"
MANIFEST = ROOT / "manifests/manifest_16023396.xml"
LOCK = json.loads((ROOT / "manifests/inputs.json").read_text(encoding="utf-8"))
PATCH = ROOT / "patches/tb522fu-sysvipc.patch"
FRAGMENT = ROOT / "configs/tb522fu_defconfig"
HEADER = "include/linux/sched.h"
FEATURES = ("SYSVIPC", "POSIX_MQUEUE", "IPC_NS", "PID_NS", "DEVTMPFS",
            "NETFILTER_XT_MATCH_ADDRTYPE")
TRUSTED = '"certs/stock-gki-module.pem"'


def require(condition, message):
    if not condition:
        raise ValueError(message)


def checked(name, data):
    require(hashlib.sha256(data).hexdigest() == LOCK["sha256"][name],
            f"SHA-256 mismatch for {name}")
    return data


def download(name):
    urls = LOCK["urls"]
    if name == "vmlinux.btf":
        # Byte range of .BTF in the unstripped ELF from this CI build only.
        req = Request(urls["ci"] + "vmlinux", headers={"Range": "bytes=24380556-30515145"})
    elif name == "common/" + HEADER:
        req = urls["common"] + HEADER
    else:
        req = urls["ci"] + name
    with urlopen(req, timeout=120) as response:
        if name == "vmlinux.btf":
            require(response.status == 206, "CI did not serve the .BTF byte range")
        return response.read(40 * 1024 * 1024)


def cached(name, fetch=False, data=None):
    path = CACHE / name
    if path.is_file():
        return checked(name, path.read_bytes())
    if data is None:
        require(fetch, f"Missing {name}. Run prepare.py --fetch first.")
        data = download(name)
    checked(name, data)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as stream:
        stream.write(data)
    return data


def parse_config(data):
    result = {}
    for line in data.decode().splitlines():
        m = re.fullmatch(r"CONFIG_(\w+)=(.+)|# CONFIG_(\w+) is not set", line)
        if m:
            result[m[1] or m[3]] = m[2] or "n"
    return result


def check_config(opts, candidate):
    for key in ("ARM64 ARM64_4K_PAGES 64BIT ANDROID_KABI_RESERVE MODULES MODVERSIONS "
                "MODULE_SIG MODULE_SIG_ALL MODULE_SIG_PROTECT SYSTEM_TRUSTED_KEYRING "
                "TRIM_UNUSED_KSYMS NAMESPACES NET SYSCTL UTS_NS NET_NS "
                "NETFILTER_XTABLES NETFILTER_ADVANCED VETH BRIDGE NF_NAT SECCOMP_FILTER "
                "BLK_DEV_LOOP EXT4_FS DEBUG_INFO_BTF LTO_NONE").split():
        require(opts.get(key) == "y", f"{key} must stay enabled")
    for key in ("CGROUP_PIDS", "CFS_BANDWIDTH", "USER_NS"):
        require(opts.get(key) == "n", f"Unexpected {key} setting")
    for key in FEATURES:
        require(opts.get(key, "n") == ("y" if candidate else "n"), f"Unexpected {key} setting")
    require(opts.get("MODULE_SIG_KEY") == '"certs/signing_key.pem"', "Unexpected signing key path")
    require(opts.get("SYSTEM_TRUSTED_KEYS") == (TRUSTED if candidate else '""'),
            "Unexpected trusted keys")
    require(LOCK["clang"] in opts["CC_VERSION_TEXT"], "Unexpected toolchain")


def image_config(image):
    require(image[56:60] == b"ARM\x64", "Expected uncompressed ARM64 Image")
    return zlib.decompress(image[image.index(b"IKCFG_ST\x1f\x8b") + 8:], 31)


def extract_reference(image):
    checked("Image", image)
    require(b"Linux version " + LOCK["release"].encode() + b" " in image, "Unexpected CI release")
    cfg = checked("stock.config", image_config(image))
    check_config(parse_config(cfg), False)
    # Offset and length apply to CI build 16023396. Extract only the public X.509 certificate.
    der = checked("stock-gki-module.der", image[34577152:34577152 + 1357])
    lines = textwrap.wrap(base64.b64encode(der).decode("ascii"), 64)
    pem = "\n".join(["-----BEGIN CERTIFICATE-----", *lines, "-----END CERTIFICATE-----", ""])
    cached("stock.config", data=cfg)
    cached("stock-gki-module.der", data=der)
    cached("stock-gki-module.pem", data=checked("stock-gki-module.pem", pem.encode("ascii")))


def check_sources(check_tree):
    doc = ET.fromstring(checked(MANIFEST.name, MANIFEST.read_bytes()))
    projects = {p.attrib["path"]: p.attrib["revision"] for p in doc.findall("project")}
    require(len(projects) == 34 and all(re.fullmatch("[a-f0-9]{40}", v) for v in projects.values()),
            "Expected 34 pinned projects")
    require(projects["common"] == LOCK["common"] and projects["build/kernel"] == LOCK["kleaf"],
            "Unexpected common or Kleaf revision")
    if check_tree:
        for path, revision in projects.items():
            git = ["git", "-C", str(TREE / path)]
            head = subprocess.check_output(git + ["rev-parse", "HEAD"], text=True).strip()
            require(head == revision and not subprocess.check_output(git + ["status", "--porcelain"]),
                    f"Revision drift or dirty checkout in {path}")
    fragment = parse_config(checked(FRAGMENT.name, FRAGMENT.read_bytes()))
    require(fragment == dict.fromkeys(FEATURES, "y") | {"SYSTEM_TRUSTED_KEYS": TRUSTED},
            "Unexpected defconfig fragment")
    tested = checked("tested.config", (ROOT / "configs/tested.config").read_bytes())
    check_config(parse_config(tested), True)
    return doc


def check_patch(source):
    """Verify both exact file hashes so a skipped hunk cannot pass this check."""
    patch = checked(PATCH.name, PATCH.read_bytes())
    checked("common/" + HEADER, source)
    with tempfile.TemporaryDirectory() as temp:
        header = Path(temp) / HEADER
        header.parent.mkdir(parents=True)
        header.write_bytes(source)
        env = dict(os.environ, GIT_CEILING_DIRECTORIES=str(Path(temp).resolve().parent))
        for flags in (["--check"], [], ["--reverse", "--check"], ["--reverse"]):
            subprocess.run(["git", "-c", "core.autocrlf=false", "apply",
                            "--whitespace=error", *flags, "-"], input=patch,
                           cwd=temp, env=env, check=True)
            applied = flags in ([], ["--reverse", "--check"])
            checked(("patched/" if applied else "common/") + HEADER, header.read_bytes())
            if flags == []:
                patched = header.read_bytes()
        return patched


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fetch", action="store_true", help="Download missing pinned inputs")
    parser.add_argument("--patch-only", action="store_true",
                        help="Check just the manifest, fragment, header and patch")
    parser.add_argument("--tree", action="store_true", help="Also verify all work/src checkouts")
    args = parser.parse_args()
    try:
        check_sources(args.tree)
        name = "common/" + HEADER
        check_patch((TREE / name).read_bytes() if args.tree else cached(name, args.fetch))
        print("Manifest, defconfig fragment and patch round trip verified.")
        if not args.patch_only:
            extract_reference(cached("Image", args.fetch))
            cached("kernel_aarch64_Module.symvers", args.fetch)
            cached("vmlinux.btf", args.fetch)
            print("Verified CI Image, IKCONFIG, public certificate, Module.symvers and BTF.")
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
