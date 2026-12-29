#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Check a Kleaf ARM64 dist directory against Google CI build 16023396."""

import argparse
import hashlib
import json
from pathlib import Path
import struct

from prepare import ROOT, cached, check_config, image_config, parse_config, require


STRUCTS = ("task_struct", "signal_struct", "nsproxy", "pid", "pid_namespace",
           "ipc_namespace", "ipc_ids", "user_namespace", "ucounts", "net")


def changes(a, b):
    return {key: [a.get(key), b.get(key)] for key in sorted(a.keys() | b.keys())
            if a.get(key) != b.get(key)}


def btf(path):
    with path.open("rb") as f:
        hdr = f.read(64)
        if hdr[:6] != b"\x7fELF\x02\x01" or struct.unpack_from("<H", hdr, 18)[0] != 183:
            raise ValueError("Expected little-endian AArch64 ELF64")
        offset, = struct.unpack_from("<Q", hdr, 40)
        stride, count, names = struct.unpack_from("<HHH", hdr, 58)
        if stride != 64 or names >= count:
            raise ValueError("Invalid section headers")
        f.seek(offset)
        table = list(struct.iter_unpack("<IIQQQQIIQQ", f.read(count * stride)))

        def read(row):
            f.seek(row[4])
            data = f.read(row[5])
            if len(data) != row[5]:
                raise ValueError("Short ELF read")
            return data

        strings = read(table[names])
        for row in table:
            if strings[row[0]:row[0] + 5] == b".BTF\0":
                return read(row)
        raise ValueError("No BTF section")


def layouts(data):
    # Raw .BTF, little-endian v1. Type IDs are local to each build.
    magic, version, _, hdr, off, n, strings, size = struct.unpack_from("<HBB5I", data)
    p, end, strings = hdr + off, hdr + off + n, hdr + strings
    if (magic, version) != (0xEB9F, 1) or not (24 <= hdr <= p < end <= strings < strings + size <= len(data)):
        raise ValueError("Invalid BTF header")

    def name(index):
        if index >= size:
            raise ValueError("Invalid BTF string offset")
        start = strings + index
        return data[start:data.index(b"\0", start, strings + size)].decode()

    types = [None]
    targets = {}
    while p < end:
        label, info, val = struct.unpack_from("<III", data, p)
        kind, count = (info >> 24) & 31, info & 0xffff
        if not 1 <= kind <= 19:
            raise ValueError(f"Unsupported BTF kind {kind}")
        if kind == 4 and name(label) in STRUCTS:
            key = name(label)
            targets.setdefault(key, []).append(len(types))
        types.append((kind, val, count, p + 12, info >> 31))
        p += 12 + {1: 4, 3: 12, 4: 12 * count, 5: 12 * count, 6: 8 * count,
                   13: 8 * count, 14: 4, 15: 12 * count, 17: 4, 19: 12 * count}.get(kind, 0)
    if p != end or "task_struct" not in targets:
        raise ValueError("Missing task_struct or truncated BTF")

    def width(type_id):
        kind, val, _, pos, _ = types[type_id]
        if kind in (8, 9, 10, 11, 18):  # typedef, qualifiers, type tag
            return width(val)
        if kind == 3:
            elem, _, length = struct.unpack_from("<III", data, pos)
            return width(elem) * length
        if kind == 2:
            return 64
        if kind in (1, 4, 5, 6, 16, 19):
            return val * 8
        raise ValueError(f"Unexpected member type {kind}")

    def members(type_id, base=0):
        _, _, count, pos, packed = types[type_id]
        for i in range(count):
            label, child, bit = struct.unpack_from("<III", data, pos + 12 * i)
            bits = bit >> 24 if packed else 0
            offset = base + (bit & 0xffffff if packed else bit)
            if label == 0 and types[child][0] in (4, 5):
                # Android's KABI macros promote both fields through anonymous unions.
                yield from members(child, offset)
            else:
                yield name(label) or f"<unnamed@{offset}>", [offset, bits or width(child)]

    result = {}
    for key, ids in targets.items():
        # Different compilation units may provide identical layouts under new IDs.
        for t in ids:
            layout = types[t][1], dict(members(t))
            if key in result and result[key] != layout:
                raise ValueError(f"Conflicting layouts for struct {key}")
            result[key] = layout
    return result


def compare_layouts(reference, built, candidate):
    # Both reserve field aliases and the new SysV fields are visible in BTF.
    require(set(reference) == set(built) == set(STRUCTS), "Missing protected BTF types")
    ipc = {"sysvsem": [3616 * 8, 8 * 8], "sysvshm": [3624 * 8, 16 * 8]}
    expected = {name: [None, value] for name, value in ipc.items()} if candidate else {}
    sizes = {}
    for key in STRUCTS:
        size_a, members_a = reference[key]
        size_b, members_b = built[key]
        delta = changes(members_a, members_b)
        if size_a != size_b or delta != (expected if key == "task_struct" else {}):
            raise ValueError(f"Unexpected BTF change in {key} ({size_a} -> {size_b} bytes): {delta}")
        sizes[key] = size_b
    require(sizes["task_struct"] == 4800, "Unexpected task_struct size")
    return sizes


def check_image(image, candidate):
    suffix = "-dirty" if candidate else ""
    release = f"6.6.139-android15-8-g5d4cdf2ffe45{suffix}-4k"
    require(b"Linux version " + release.encode() + b" " in image, "Unexpected kernel release")
    if candidate:
        require(cached("stock-gki-module.der") in image, "Missing public module certificate")
    cfg = image_config(image)
    opts = parse_config(cfg)
    check_config(opts, candidate)
    return {
        "release": release,
        "image_sha256": hashlib.sha256(image).hexdigest(),
        "config_sha256": hashlib.sha256(cfg).hexdigest(),
        "config_changes": changes(parse_config(cached("stock.config")), opts),
    }


def compare(folder, candidate, image=None):
    if image is None:
        image = (folder / "Image").read_bytes()
    report = check_image(image, candidate)
    table = "kernel_aarch64_Module.symvers"
    symvers = cached(table)
    require((folder / table).read_bytes() == symvers, "Symbol table or CRCs differ from CI")
    report["identical_symbol_rows"] = len(symvers.splitlines())
    # For this uncompressed arm64 kernel the full .BTF section survives in Image.
    raw = btf(folder / "vmlinux")
    require(raw and raw in image, "Image and vmlinux BTF differ")
    report["btf_sha256"] = hashlib.sha256(raw).hexdigest()
    report["btf_sizes_bytes"] = compare_layouts(
        layouts(cached("vmlinux.btf")), layouts(raw), candidate)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("baseline", "candidate"))
    parser.add_argument("--dist", type=Path, help="Defaults to work/out/<mode>")
    args = parser.parse_args()
    try:
        folder = args.dist or ROOT / "work/out" / args.mode
        print(json.dumps(compare(folder, args.mode == "candidate"), indent=2))
    except (OSError, ValueError, IndexError, struct.error) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
