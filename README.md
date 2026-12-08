# Rota

Rota is a custom Linux distribution build for the Anbernic RG Rotate handheld console, featuring a trimmed kernel, Arch Linux ARM rootfs, and a QEMU-based CI test harness.

## Quick Start

- Host setup (cross toolchain, qemu-user binfmt, the `upstream/` source clones and the ALARM tarball the build expects) is in [`docs/HOST-SETUP.md`](docs/HOST-SETUP.md). All pinned inputs are in [`build/pins.env`](build/pins.env).
- Build the OS image and components using `build/build.sh` (the `rootfs`, `melonds` and `image` stages call `sudo`; see [`build/README.md`](build/README.md)):
  ```bash
  ./build/build.sh
  ```
- Run the local CI gate using `qemu/ci.sh` (incremental build, frontend unit tests, QEMU boot tests; takes over 10 minutes):
  ```bash
  ./qemu/ci.sh
  ```
  `CI_STEPS="ctest"` selects steps. `qemu/hooks/pre-push` runs the same gate as a git pre-push hook.

Nothing here flashes a device; writing an SD card is a separate, explicit step (`build/flash-sd.sh`, which verifies the image against `SHA256SUMS` and refuses non-removable disks).

## CI

GitHub Actions (`.github/workflows/ci.yml`) runs `bash -n`, `py_compile`, `shellcheck -S warning` on every shell script, and the frontend host build with its unit tests. The image build and QEMU boot tests need the upstream clones, `sudo` and several GB of inputs, so they only run in the local gate.
