# Rota

Build scripts, patches and a QEMU test harness for **Rotate OS**, a minimal Arch Linux ARM (aarch64) image for the
Anbernic RG Rotate handheld (Unisoc T618 / UMS512, 720x720 swivel touch screen, Mali-G52).

The goals, in order: game performance, battery life, a games-first swivel UX, and optionally Waydroid.

## Status

Early and unproven on hardware. Everything here builds on an x86-64 Linux host, and the image boots under QEMU `virt`
(generic Arch ARM kernel). **The Rotate kernel, U-Boot and SPL have never been booted on a real RG Rotate**, and nothing in
this repository has been flashed by the author yet. Treat the flashing steps as untested and read
[docs/DEVICE-STEPS.md](docs/DEVICE-STEPS.md) in full first; a bad SPL write needs BootROM download mode to recover.

Known gaps are listed in [build/README.md](build/README.md#not-verified--known-gaps). Audio, Wi-Fi/BT firmware
extraction, deep sleep and the PGO melonDS core are unverified on the device.

## What is in the repo

| Path | Contents |
|---|---|
| `build/` | Staged image build: SPL, U-Boot, trimmed mainline-based kernel, melonDS, Arch ARM rootfs, SD image. Pins in `build/pins.env`, patches in `build/patches/`. |
| `frontend/` | `rotate-frontend` (SDL2/KMSDRM games menu) and `rotate-swiveld` (swivel-switch daemon). C++17, CMake, unit tests. |
| `qemu/` | QEMU aarch64 harness: boots the built image, checks DRM mode, SSH, virtio, and the swivel code path. |
| `docs/` | Host setup, device steps, kernel trim proposal and evidence, research notes. |

Upstream components (not vendored here, fetched at build time at pinned commits): Linux (`thwonp/linux-mainline-sprd`),
U-Boot (`crackerjacques/u-boot-ums512`), SPL (`thwonp/ums512_spl`), Arch Linux ARM, PortMaster, melonDS DS core.
No vendor firmware is shipped; Wi-Fi/DSP firmware is extracted from the device's own eMMC on first boot.

## Building

Host: Ubuntu-like x86-64 with sudo, an aarch64 GCC cross toolchain and qemu-user binfmt. Package list and versions in
[docs/HOST-SETUP.md](docs/HOST-SETUP.md). A full build needs tens of GB of disk and network access.

```sh
build/build.sh -h             # usage and stage list
build/build.sh                # spl uboot kernel melonds rootfs image
build/build.sh kernel         # a single stage
FORCE=1 build/build.sh uboot  # ignore the cache stamp
```

`build.sh` expects the upstream source clones in `upstream/` (see `docs/HOST-SETUP.md`); output lands in
`build/out/`. The `rootfs` and `image` stages use `sudo` (nspawn, loop devices). The image stage only touches a
regular file via a loop device, never a real block device.

## Writing an SD card

```sh
sudo build/flash-sd.sh /dev/sdX   # asks for confirmation
```

`flash-sd.sh` verifies the image against `SHA256SUMS` when that file sits next to the image and lists it. If the manifest or the entry is missing it only prints a warning and still continues, so confirm the checksum yourself. Check the device node twice. The one-time SPL write to eMMC is separate and described in `docs/DEVICE-STEPS.md`.

## Testing

```sh
qemu/smoke-test.sh            # boot the built image under QEMU and run guest checks
qemu/ci.sh                    # the full local gate (build, frontend tests, QEMU runs)
cmake -S frontend -B frontend/build && cmake --build frontend/build && ctest --test-dir frontend/build
```

GitHub Actions runs only syntax checks, ShellCheck and the frontend tests; the image build and QEMU runs are too heavy for it.

## License

The original code and scripts in this repository are MIT-licensed (see [LICENSE](LICENSE)); several files carry a
per-file `SPDX-License-Identifier: MIT` marker. Third-party material keeps its own license:

Licensing is by path; the table below is the authority. Only some files carry a per-file `SPDX-License-Identifier`
marker (for example `build/ref/sprd-ums512.conf`, which is `GPL-2.0`, and several of the original scripts, which are
`MIT`). The patch files under `build/patches/` and the Armbian board file `build/ref/anbernic-rg-rotate.csc` carry none,
so their license comes from this table.

| Path | License | Provenance / text |
| --- | --- | --- |
| Original code, scripts, docs (default) | MIT | `LICENSE` (Dakoda Stemen) |
| `build/tools/dsbench.c` | MIT | copied from thwonp/plorpOS; notice in the file header; `LICENSES/plorpOS-MIT.txt` |
| `build/patches/melonds/` | MIT for the plorpOS changes (melonDS itself is GPL-3.0) | thwonp/plorpOS; `build/patches/melonds/NOTICE`; `LICENSES/plorpOS-MIT.txt` |
| `build/rootfs/` base618-derived scripts | MIT | thwonp/base618; `build/rootfs/NOTICE-base618.txt`; `LICENSES/base618-MIT.txt` |
| `build/patches/kernel/`, `build/patches/uboot/`, `build/patches/spl/` | GPL-2.0 (changes to Linux, U-Boot, SPL) | `LICENSES/GPL-2.0.txt` (copied from torvalds/linux `LICENSES/preferred/GPL-2.0`); the patch files carry no per-file SPDX marking |
| `build/ref/` | GPL-2.0 | Verbatim copies of Armbian Build Framework files (<https://github.com/armbian/build>: `config/sources/families/sprd-ums512.conf`, `config/boards/anbernic-rg-rotate.csc`), unmodified; `sprd-ums512.conf` carries `SPDX-License-Identifier: GPL-2.0` in its header (lines 2-7), the `.csc` file has no marker; `LICENSES/GPL-2.0.txt` |
| `frontend/assets/fonts/` | DejaVu | `frontend/assets/fonts/LICENSE-DejaVu.txt` |

Built images contain GPL software (kernel, U-Boot, Arch Linux ARM packages); distributing an image carries those obligations.
