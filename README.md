# Kora

KoraOS, the whole system, in one checkout: the kernel, the userland, KoraCLI
and the emulators are submodules here, each its own repository in
[kora-os](https://github.com/kora-os), pinned together at commits that pass
the system's tests. Build, run and test everything from here.

| Path | Repository | What |
| --- | --- | --- |
| `kernel/` | [kora-os/kernel](https://github.com/kora-os/kernel) | The kernel and the SDK (libc, libk, libconsole, libscreen), the probes |
| `userland/` | [kora-os/userland](https://github.com/kora-os/userland) | init, screens, consoles, the file tools, demos, fonts |
| `koracli/` | [kora-os/koracli](https://github.com/kora-os/koracli) | KoraCLI, the shell, and MicroPython |
| `emulators/zx/` | [kora-os/emulator-zx](https://github.com/kora-os/emulator-zx) | `gozx`, the ZX Spectrum |
| `emulators/c64/` | [kora-os/emulator-c64](https://github.com/kora-os/emulator-c64) | `go64`, the Commodore 64 |

Kora itself holds what spans them: the build that assembles the volume, the
QEMU smoke test and its storage tests (`tests/`), the feature status list
(`project_doc/features.yaml`), the roadmap and the [manifesto](MANIFESTO.md).

## Quick start

```sh
git clone --recurse-submodules https://github.com/kora-os/kora.git
cd kora
./build.sh --run
```

| Command | Result |
| --- | --- |
| `./build.sh --run` | Build and open a QEMU `virt` window. At the KoraCLI prompt, type `!gozx` or `!go64`. |
| `./run.sh` | Open the last build again, without building (a target never built is built first). |
| `./run.sh --build` | Build, then run: the same as `./build.sh --run`. |
| `./run.sh --writable` | Run on a writable copy of the volume, `build/run/koraos.img`, kept between runs until the volume is rebuilt (`--fresh` starts it again). What a program wrote is on it once the file is closed. |
| `./run.sh --target qemu_raspi3b` | Run the Pi 3 in QEMU (`qemu_raspi4b`, the Pi 4), with the volume as its ramdisk. |
| `./run.sh --headless` | The serial line only, no window: the kernel's debug console, with a copy of what the screens show. |
| `./build.sh --smoke` | Build and run both emulator smoke tests in headless QEMU. |
| `./build.sh --release --sd-image` | Build both Pi versions and write the 128 MiB image at `build/koraos-boot.img`. |
| `./build.sh --release --install-to /Volumes/BOOT` | Build both Pi versions and copy the boot files to an existing SD mount. |
| `./build.sh --target hw_raspi4b --release --sd-image pi4.img` | Make an SD image for the Pi 4. |
| `./build.sh --userfs-only` | Assemble `build/userfs/koraos.img` only, for kernel builds of your own. |

A bare `./build.sh` builds QEMU `virt` and leaves the outputs in `build/`. Select multiple targets with repeated `--target` flags or use `--target all` for all five kernel targets. For example, `./build.sh --target qemu_raspi3b --run` builds and launches the Pi 3 QEMU variant with the system embedded in its ramdisk. Prefer `virt` for interactive keyboard testing. For a full option list, run `./build.sh --help` and `./run.sh --help`; `run.sh` passes `--smp`, `--accel hvf` and QEMU's own arguments (after `--`) to `kernel/run-qemu.sh`.

The Pi kernels write to the SD card and USB drives; add `--storage-read-only` for kernels that never do. Use `--sd-size` to choose another SD image size in MiB, or set `--build-dir` to keep independent build trees. `./build.sh clean` removes generated outputs from the selected build directory. `--clean` clears the same outputs before rebuilding. Custom SD images outside the generated directories are kept.

On macOS, install the tools with `brew install cmake llvm lld mtools ripgrep qemu` and have Python 3 and Git available. On Ubuntu, install `git python3 cmake make clang lld llvm mtools ripgrep qemu-system-arm`. QEMU is required for `--run` and `--smoke`.

## Using KoraOS

The [user guide](docs/guide/README.md) starts from the first screen: KoraCLI
and its keys, the modes, files and volumes, and a program each in Python,
Classic BASIC and BBC BASIC to type in. Its pictures come from
`scripts/screenshots.py`, which boots the `virt` build in QEMU and types
into KoraCLI as a person would (`--list` names its scenes).

## How the volume is assembled

The kernel's probes (`kernel/cmake/probes`), `userland` and `koracli` are
CMake projects built with the kernel's SDK (`kernel/cmake/koraos-sdk.cmake`).
Each installs into a stage of its own under `build/stage/` as the volume lays
it out (`bin/`, `fonts/`, `koracli/`, `python/`, `tests/`...); the stages are
merged (a file two components install is an error) and written to the FAT32
image in order. The emulators then add themselves with their own
`tools/install_image.py` and `tools/startup.py` hooks, and the kernels are
built around the image (`kernel/build.sh --userfs-dir build/userfs`).
`build/sources.json` records the commit of each component and whether it had
local changes. Override a component's checkout with `--source NAME=DIR`
(`kernel`, `userland`, `koracli`, `zx` or `c64`).

## Tests

The system's tests run here, on the image kora assembles. CI runs them all
(`.github/workflows/system.yml`); by hand:

```sh
./build.sh --userfs-only
kernel/build.sh --target qemu_virt --ramdisk 16M --build-dir build/kernel --userfs-dir build/userfs
tests/run-qemu-smoke.py --target qemu_virt --ramdisk 16
tests/run-qemu-write.py          # a writable VirtIO root, checked on the host
tests/run-qemu-storage-write.py  # SD card and USB drive writes (raspi3b, raspi4b)
```

Each component has its own fast tests (host tests, the libc, the MicroPython
tests): see its README.

## Working on a component

Each submodule is a full clone of its repository. Run `scripts/setup-forks.sh`
once: it gives kora and every submodule the usual remotes, `origin` your fork
and `upstream` kora-os's. Then work in a submodule as in any repository:
branch, commit, push to your fork, open a pull request on kora-os's.

- **A component's CI** runs its own tests and this repository's system
  workflow, with the change in its submodule and the other components at
  their `main`.
- **A change across repositories** (a syscall in the kernel, its use in
  KoraCLI, a smoke step here) uses one branch name everywhere: the system
  workflow picks up the branch of the same name in your forks of the other
  components and of kora, so each PR is tested with the others. Merge the
  components in dependency order (kernel first), then kora's.
- **Pins** move to the components' `main` by pull request: `Bump pins` opens
  one every six hours when there is something new (merge it when green), or
  run `scripts/bump.sh` on a branch, with the smoke steps that go with a
  change.

## SD card and generated files

The SD image uses a single FAT32 boot volume. Mount the card on your computer to add media and firmware under `emulators/`, which KoraOS exposes as `emulators:`.

| Emulator | Program images | Firmware |
| --- | --- | --- |
| ZX Spectrum | `emulators/zx/images/` | `emulators/zx/roms/` |
| Commodore 64 | `emulators/c64/images/` | `emulators/c64/roms/` |

`go64` boots with the bundled MEGA65 Open ROMs. Put a licensed ROM set in its own directory, for example `emulators/c64/roms/my-set/`, and pass `--rom emulators:c64/roms/my-set`. [C64 ROM filenames and sizes](https://github.com/kora-os/emulator-c64#bring-your-own-roms-and-programs)

`--install-to` updates boot and application files on an existing directory or mounted filesystem. It preserves files already in each emulator's `config/`, `roms/`, and `images/` directories and keeps the existing `config.txt` and `s/` files. If `s/startup.py` exists, only missing emulator startup hooks are appended. `--sd-image` creates an image file which can be flashed onto a card.

The assembled QEMU disk is `build/userfs/koraos.img`. Emulator smoke test logs and screenshots are under `build/smoke/`. Builds run with `--smoke` include test fixtures in their userfs. Use an ordinary build to produce a card with an empty media directory.
