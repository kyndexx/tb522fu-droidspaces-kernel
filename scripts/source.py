#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Assemble the v1.0.0 source archive without a kernel build or a device."""

import argparse
import base64
import hashlib
import io
import lzma
from pathlib import Path, PurePosixPath
import posixpath
import subprocess
import tarfile
import tempfile
from urllib.request import urlopen

from package import AVB_SHA256, AVB_URL, MKBOOTIMG, digest
from prepare import ROOT, HEADER, FRAGMENT, cached, check_patch, check_sources, require


CACHE = ROOT / "work/archive-inputs"
NAME = "kernel-source-v1.0.0"
NOTICE = (b"/* Modified by kyndexx on 2026-12-27 for TB522FU. Adapted the SYSVIPC layout "
          b"by nullptr-t-oss. Notice added 2026-12-29. */\n")
PROJECTS = ("common", "build/kernel", "build/bazel_common_rules", "kernel/configs", "tools/mkbootimg")
OMIT = {"tools/testing/selftests/sgx/sign_key.pem", "tools/perf/tests/pe-file.exe"}
FILES = (
    "LICENSE", "configs/tb522fu_defconfig", "configs/tested.config",
    "docs/provenance.md", "docs/source.md", "manifests/inputs.json",
    "manifests/manifest_16023396.xml", "patches/tb522fu-sysvipc.patch",
    "scripts/sync.py", "scripts/prepare.py", "scripts/build.sh", "scripts/compare.py",
    "scripts/package.py", "scripts/source.py",
)


def repository(project, fetch):
    repo = CACHE / project.get("path").replace("/", "-")
    revision = project.get("revision")
    if not repo.exists():
        require(fetch, f"Missing {repo.name}. Run with --fetch.")
        subprocess.run(["git", "init", "--quiet", "--bare", repo], check=True)
    git = ["git", "-C", repo, "-c", "core.autocrlf=false", "-c", "core.eol=lf"]
    if subprocess.run(git + ["cat-file", "-e", revision + "^{commit}"],
                      stderr=subprocess.DEVNULL).returncode:
        require(fetch, f"Missing {revision}. Run with --fetch.")
        url = "https://android.googlesource.com/" + project.get("name")
        subprocess.run(git + ["fetch", "--depth=1", "--no-tags", url,
                              revision + ":refs/heads/pinned"], check=True)
    return git, revision


def add(out, name, data, mode=0o644, link=None):
    require(not name.startswith("/") and ".." not in PurePosixPath(name).parts, name)
    info = tarfile.TarInfo(f"{NAME}/{name}")
    info.mode = mode
    if link is not None:
        dest = posixpath.normpath(posixpath.join(posixpath.dirname(name), link))
        require(dest.startswith("source/"), f"Link outside source tree: {name}")
        info.type, info.linkname = tarfile.SYMTYPE, link
    else:
        info.size = len(data)
    out.addfile(info, io.BytesIO(data))


def snapshot(out, project, fetch):
    """Stream tracked upstream blobs, retaining Linux-only paths, modes and symlinks."""
    key = project.get("path")
    git, rev = repository(project, fetch)
    entries = subprocess.check_output(git + ["ls-tree", "-rz", rev]).split(b"\0")
    blobs = {}
    for row in filter(None, entries):
        fields, path = row.split(b"\t", 1)
        mode, kind, oid = fields.split()
        require(kind == b"blob", "Unexpected submodule")
        blobs[path.decode()] = (mode, oid)
    count = 0
    found = set()
    # No checkout or index. The kernel contains Linux names such as aux.c.
    with tempfile.TemporaryFile() as ids:
        for mode, oid in blobs.values():
            ids.write(oid + b"\n")
        ids.seek(0)
        with subprocess.Popen(git + ["cat-file", "--batch", "--buffer"], stdin=ids,
                              stdout=subprocess.PIPE, bufsize=1024 * 1024) as proc:
            for path, (mode, oid) in blobs.items():
                obj, kind, size = proc.stdout.readline().split()
                require(obj == oid and kind == b"blob", path)
                data = proc.stdout.read(int(size))
                require(len(data) == int(size) and proc.stdout.read(1) == b"\n", path)
                if key == "common" and path in OMIT:
                    continue
                if key == "tools/mkbootimg" and path not in MKBOOTIMG:
                    continue
                require(mode in (b"100644", b"100755", b"120000"), path)
                link = data.decode() if mode == b"120000" else None
                blob = b"blob %d\0" % len(data) + data
                require(hashlib.sha1(blob, usedforsecurity=False).hexdigest().encode() == oid, path)
                if key == "common" and path == HEADER:
                    data = check_patch(data) + NOTICE
                    found.add(path)
                elif key == "tools/mkbootimg":
                    require(digest(data) == MKBOOTIMG[path], path)
                    found.add(path)
                add(out, f"source/{key}/{path}", data, 0o777 if link else int(mode, 8) & 0o777, link)
                count += 1
            require(not proc.stdout.read(1) and proc.wait() == 0, f"Incomplete Git stream: {key}")
    if key == "common":
        require(HEADER in found, "Missing patched header")
    if key == "tools/mkbootimg":
        require(found == set(MKBOOTIMG), "Missing boot tools")
    print(key, rev, count, "files", flush=True)


def assemble(out, fetch):
    manifest = check_sources(False)
    projects = {p.get("path"): p for p in manifest.findall("project")}
    for item in FILES:
        add(out, item, (ROOT / item).read_bytes(), 0o755 if item.startswith("scripts/") else 0o644)
    add(out, "README.md", b"# TB522FU kernel source for v1.0.0\n\n"
        b"See [Source and build instructions](docs/source.md) and "
        b"[Licensing and provenance](docs/provenance.md).\n")
    add(out, "source/common/certs/stock-gki-module.pem", cached("stock-gki-module.pem"))
    add(out, "source/tb522fu/tb522fu_defconfig", FRAGMENT.read_bytes())
    add(out, "source/tb522fu/BUILD.bazel", b'exports_files(["tb522fu_defconfig"])\n')
    for link in projects["build/kernel"].findall("linkfile"):
        dst = "source/" + link.get("dest")
        src = "source/build/kernel/" + link.get("src")
        add(out, dst, b"", 0o777, posixpath.relpath(src, posixpath.dirname(dst)))
    avb = CACHE / "avbtool.py"
    if not avb.exists() and fetch:
        with urlopen(AVB_URL, timeout=90) as response:
            data = base64.b64decode(response.read())
        require(digest(data) == AVB_SHA256, "Unexpected avbtool.py")
        avb.write_bytes(data)
    data = avb.read_bytes()
    require(digest(data) == AVB_SHA256, "Unexpected avbtool.py")
    add(out, "source/avb/avbtool.py", data, 0o755)
    for path in PROJECTS:
        snapshot(out, projects[path], fetch)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fetch", action="store_true", help="Fetch missing source snapshots and avbtool")
    args = parser.parse_args()
    target = ROOT / "work" / (NAME + ".tar.xz")
    if target.exists():
        parser.error("Preserve the existing source archive before assembling another")
    CACHE.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=CACHE) as tmp:
        archive = Path(tmp) / target.name
        with lzma.open(archive, "wb", preset=1) as compressed:
            with tarfile.open(fileobj=compressed, mode="w|", bufsize=1024 * 1024) as out:
                assemble(out, args.fetch)
        archive.rename(target)
    sha = hashlib.sha256()
    with target.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            sha.update(block)
    print(sha.hexdigest(), target.name)


if __name__ == "__main__":
    main()
