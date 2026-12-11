#!/usr/bin/env python
# Copyright (c) 2026, NVIDIA CORPORATION & AFFILIATES. All rights reserved.

"""Print the latest stable RAPIDS release as a version glob, e.g. ``26.12.*``.

Usage:
    latest_stable_version.py [--tag] pip PACKAGE   # query PyPI for PACKAGE (e.g. cudf-cu13)
    latest_stable_version.py [--tag] conda         # query the rapidsai conda channel

With --tag, print the zero-padded container image tag (e.g. ``26.06``)
instead of a version glob.

Only final releases (``YY.MM.PP``) are considered; nightlies, alphas and
other pre-releases are ignored.
"""

import json
import re
import subprocess
import sys

# final releases only: no `a`/`rc`/`.dev` suffixes
FINAL_RELEASE = re.compile(r"^(\d+)\.(\d+)\.(\d+)$")


def pip_versions(package):
    # Use pip instead of urllib: pip ships its own CA bundle, whereas urllib
    # relies on system certificates that are missing in some CI containers (rockylinux).
    out = subprocess.run(
        [
            sys.executable,
            "-m",
            "pip",
            "index",
            "versions",
            package,
            "--isolated",
            "--index-url",
            "https://pypi.org/simple",
        ],
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    for line in out.splitlines():
        if line.startswith("Available versions:"):
            return [v.strip() for v in line.split(":", 1)[1].split(",")]
    raise SystemExit(f"could not parse pip output for {package}:\n{out}")


def conda_versions():
    out = subprocess.run(
        [
            "conda",
            "search",
            "--json",
            "--override-channels",
            "-c",
            "rapidsai",
            "rapids",
        ],
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    return [pkg["version"] for pkg in json.loads(out)["rapids"]]


def latest(versions, tag=False):
    versions = [
        tuple(map(int, m.groups())) for v in versions if (m := FINAL_RELEASE.match(v))
    ]
    if not versions:
        raise SystemExit("no stable RAPIDS release found")
    year, month, _ = max(versions)
    return f"{year}.{month:02d}" if tag else f"{year}.{month}.*"


def main(argv):
    tag = argv[:1] == ["--tag"]
    if tag:
        argv = argv[1:]
    if argv[:1] == ["pip"] and len(argv) == 2:
        versions = pip_versions(argv[1])
    elif argv == ["conda"]:
        versions = conda_versions()
    else:
        raise SystemExit(__doc__)
    print(latest(versions, tag))


if __name__ == "__main__":
    main(sys.argv[1:])
