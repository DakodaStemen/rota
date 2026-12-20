#!/usr/bin/env python3
"""Download aarch64 SDL2/SDL2_ttf/zlib dev packages from ports.ubuntu.com and unpack them (dpkg -x, no install,
no apt config change) into a directory usable as ROTATE_AARCH64_SYSROOT for cmake/aarch64-toolchain.cmake.

usage: fetch-aarch64-sysroot.py OUT_DIR [suite]     (suite defaults to this host's VERSION_CODENAME)
libc/libstdc++/libgcc come from the host's g++-aarch64-linux-gnu cross toolchain and are skipped.
Indexes and .debs are fetched over HTTPS; every .deb (including a cached one) must match the SHA256 listed in the
Packages index or the script stops. The index's own InRelease signature is not checked (no apt keyring use).
"""
import hashlib, lzma, os, re, subprocess, sys, urllib.request

ROOTS = ["libsdl2-dev", "libsdl2-ttf-dev", "zlib1g-dev"]
SKIP = {"libc6", "libc6-dev", "libgcc-s1", "libstdc++6", "gcc-15-base", "gcc-14-base", "gcc-16-base", "libgcc-15-dev", "debconf", "dpkg", "perl-base", "install-info"}
BASE = "https://ports.ubuntu.com/ubuntu-ports"


def suite_default():
    for line in open("/etc/os-release"):
        if line.startswith("VERSION_CODENAME="):
            return line.split("=")[1].strip()
    raise SystemExit("pass a suite name")


def load_index(suite):
    pk = {}
    for pocket in (suite, suite + "-updates", suite + "-security"):
        for comp in ("main", "universe"):
            url = f"{BASE}/dists/{pocket}/{comp}/binary-arm64/Packages.xz"
            try:
                data = lzma.decompress(urllib.request.urlopen(url, timeout=60).read()).decode()
            except Exception as e:  # pocket may not exist yet
                print("skip", url, e, file=sys.stderr)
                continue
            for block in data.split("\n\n"):
                f = dict(re.findall(r"^([A-Za-z0-9-]+): (.*)$", block, re.M))
                if "Package" in f:
                    pk[f["Package"]] = f  # later pockets override
    return pk


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def deps(f):
    out = []
    for fld in ("Depends", "Pre-Depends"):
        for part in f.get(fld, "").split(","):
            name = part.strip().split("|")[0].strip().split(" ")[0].split(":")[0]
            if name:
                out.append(name)
    return out


def main():
    out = os.path.abspath(sys.argv[1])
    suite = sys.argv[2] if len(sys.argv) > 2 else suite_default()
    idx = load_index(suite)
    want, todo = [], list(ROOTS)
    while todo:
        n = todo.pop()
        if n in want or n in SKIP or n not in idx:
            continue
        want.append(n)
        todo += deps(idx[n])
    os.makedirs(out, exist_ok=True)
    dl = os.path.join(out, ".debs")
    os.makedirs(dl, exist_ok=True)
    for n in sorted(want):
        fn = os.path.join(dl, os.path.basename(idx[n]["Filename"]))
        want_sha = idx[n].get("SHA256", "").strip().lower()
        if not re.fullmatch(r"[0-9a-f]{64}", want_sha):
            raise SystemExit(f"{n}: no SHA256 in the Packages index, refusing to unpack")
        if not os.path.exists(fn) or sha256_file(fn) != want_sha:
            urllib.request.urlretrieve(f"{BASE}/{idx[n]['Filename']}", fn + ".part")
            got = sha256_file(fn + ".part")
            if got != want_sha:
                os.remove(fn + ".part")
                raise SystemExit(f"{n}: sha256 {got} != index {want_sha}")
            os.replace(fn + ".part", fn)
        subprocess.check_call(["dpkg", "-x", fn, out])
    print(f"unpacked {len(want)} packages into {out}")


main()
