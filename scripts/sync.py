#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Populate a dedicated x86_64 Linux Kleaf tree from the Google CI manifest."""

import argparse
import platform
import subprocess
import sys

from prepare import MANIFEST, TREE, check_sources, require


def sync(jobs):
    require(sys.platform == "linux" and platform.machine() == "x86_64",
            "Use an x86_64 Linux build host with Git and Android Repo")
    doc = check_sources(False)
    TREE.mkdir(parents=True, exist_ok=True)
    if not (TREE / ".repo").is_dir():
        require(not any(TREE.iterdir()), "Use an empty work/src directory")
        subprocess.run(["repo", "init", "-u", MANIFEST.as_uri(), "--standalone-manifest",
                        "--no-use-superproject", "--depth=1"], cwd=TREE, check=True)
    require((TREE / ".repo/manifests/default.xml").read_bytes() == MANIFEST.read_bytes(),
            "The workspace was initialized with a different manifest")
    subprocess.run(["repo", "sync", "-c", f"-j{jobs}", "--no-tags", "--no-clone-bundle",
                    "--fail-fast"], cwd=TREE, check=True)
    check_sources(True)
    for project in doc.findall("project"):
        for link in project.findall("linkfile"):
            target = TREE / project.attrib["path"] / link.attrib["src"]
            require((TREE / link.attrib["dest"]).samefile(target), "Kleaf workspace link mismatch")
    print("Verified all 34 project revisions and the Kleaf workspace links.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("-j", "--jobs", type=int, default=4, help="Number of parallel Repo jobs")
    args = parser.parse_args()
    try:
        require(args.jobs > 0, "Use at least one job")
        sync(args.jobs)
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        parser.error(str(error))
