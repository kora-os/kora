#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Run the system ./build.sh built in QEMU: the kernel from build/kernel and,
# on virt, build/userfs/koraos.img as its VirtIO disk.
set -euo pipefail
usage() {
    cat <<'USAGE'
Usage: ./run.sh [options] [-- QEMU arguments...]
  --target NAME       qemu_virt (default), qemu_raspi3b or qemu_raspi4b
  --debug | --release Build configuration to run (default: debug)
  --build-dir DIR     Distribution build directory, as in build.sh (default: build)
  --build             Build the target first (./build.sh --target NAME); a
                      target never built is built anyway
  --writable          virt: run on a writable copy of the volume,
                      build/run/koraos.img, kept between runs until the
                      volume is rebuilt (the built volume stays read-only);
                      sync (os.sync() in Python) before quitting QEMU
  --fresh             With --writable, start again from the built volume
  --headless          No QEMU window: the serial line only
Other options go to kernel/run-qemu.sh: --smp N, --gic 2|3 and --accel hvf on
virt, and its KORA_QEMU_* environment variables (kernel/run-qemu.sh --help).
On raspi3b and raspi4b the volume is the kernel's ramdisk, built in.
Build and SD installation are ./build.sh's (./build.sh --help).
USAGE
}
fail() { echo "Error: $*" >&2; exit 1; }
require_value() { [[ $# -ge 2 && -n "$2" && "$2" != --* ]] || fail "$1 requires a value"; }
root=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
target=qemu_virt
config=debug
build_dir="$root/build"
build=0
writable=0
fresh=0
headless=0
forward=()
while [[ $# -gt 0 ]]; do
    case "$1" in
        --target) require_value "$@"; target="$2"; shift 2 ;;
        --debug) config=debug; shift ;;
        --release) config=release; shift ;;
        --build-dir) require_value "$@"; build_dir="$2"; shift 2 ;;
        --build) build=1; shift ;;
        --writable) writable=1; shift ;;
        --fresh) fresh=1; shift ;;
        --headless) headless=1; shift ;;
        --help|-h) usage; exit 0 ;;
        --) forward+=("$@"); break ;;
        *) forward+=("$1"); shift ;;
    esac
done
case "$target" in qemu_virt|qemu_raspi3b|qemu_raspi4b) ;;
    hw_*) fail "$target is for a Pi: ./build.sh --target $target --install-to /Volumes/BOOT (or --sd-image)" ;;
    *) fail "Unsupported target: $target (qemu_virt, qemu_raspi3b or qemu_raspi4b)" ;; esac
[[ "$writable" == 0 || "$target" == qemu_virt ]] ||
    fail "--writable applies to qemu_virt; the raspi ramdisk is writable already, in RAM"
[[ "$fresh" == 0 || "$writable" == 1 ]] || fail "--fresh goes with --writable"
mkdir -p "$build_dir"
build_dir=$(cd "$build_dir" && pwd)
kernel="$build_dir/kernel/$config/$target/kernel.img"
userfs="$build_dir/userfs/koraos.img"

if [[ "$build" == 1 || ! -s "$kernel" || ( "$target" == qemu_virt && ! -s "$userfs" ) ]]; then
    "$root/build.sh" --target "$target" "--$config" --build-dir "$build_dir"
fi

if [[ "$target" == qemu_virt ]]; then
    disk="$userfs"
    readonly=on
    if [[ "$writable" == 1 ]]; then
        disk="$build_dir/run/koraos.img"
        mkdir -p "$(dirname "$disk")"
        if [[ "$fresh" == 1 || ! -f "$disk" || "$userfs" -nt "$disk" ]]; then
            [[ -f "$disk" && "$fresh" == 0 ]] && echo "The volume was rebuilt: $disk starts again from it"
            cp "$userfs" "$disk"
        fi
        readonly=off
    fi
    export KORA_QEMU_DISK="$disk" KORA_QEMU_DISK_READONLY="$readonly"
fi
if [[ "$headless" == 1 ]]; then export KORA_QEMU_FB=0; else export KORA_QEMU_FB="${KORA_QEMU_FB:-1}"; fi
exec "$root/kernel/run-qemu.sh" --target "$target" "--$config" --build-dir "$build_dir/kernel" \
    ${forward[@]+"${forward[@]}"}
