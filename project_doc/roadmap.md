# KoraOS Roadmap

High-level milestones for the kernel and userland. Each milestone is delivered as
a sequence of PRs (one PR per step); detailed per-milestone ledgers can live next
to this file, as `virt-plan.md` does. Update this roadmap as decisions change.
Per-feature status (wish, planned, in progress, completed) lives in
`features.yaml`, which the project website reads.

KoraOS is an open machine: a single flat identity map with no memory protection
between programs or between programs and the kernel. That is the design, not a
gap, and nothing below tries to change it (see `docs/how-userland-works.md`).

## Completed foundations

- **Boot and early bring-up**: boot chain on Pi 3/Pi 4 and QEMU, EL2/EL3 to EL1
  drop, system register helpers, boot diagnostics.
- **Exceptions and interrupts**: vector table, BCM (Pi 3) and GIC-400 / GICv2
  (Pi 4, virt) controllers, generic timer tick (`systick`).
- **Console**: unified UART console, `printf`, framebuffer terminal with
  scrolling, xterm-style escapes and scrollback; UART debug console alongside it.
- **Userland**: EL0 PIE programs loaded by the ELF loader, cooperative nested
  spawn/wait, argv, interactive shell.
- **Filesystem**: read-only FAT32 with long filenames over the `blkdev_t` seam,
  file syscalls, userland loaded from `/bin`.
- **Input and video**: Circle USB stack with HID keyboards on Pi 3 and Pi 4,
  HDMI framebuffer on both.
- **QEMU virt target**: DTB discovery, PL011, GICv2, ramfb, VirtIO block and
  keyboard; see `virt-plan.md`.
- **CI**: host unit tests, QEMU smoke tests (raspi3b and virt profiles), GitHub
  Actions with required checks.

## Milestone order

| # | Milestone | Depends on |
|---|-----------|------------|
| 6 | Kernel heap and user memory | |
| 7 | Scheduler, SMP and threads | 6 |
| 8 | Volumes and namespace | 6.1; 8.2 follows 8.1 |
| 9 | FAT32 write | 8.2 |
| 10 | Storage drivers (SD, USB mass storage) | SD: none; USB: 6.1, 7.5 |
| 11 | Hotplug (USB, HDMI) | 7, 10 |
| 12 | libc port | 6, 7, 8, 9 |
| 13 | Foundations for graphics and larger programs | 6, 9, 10 |
| 14 | Graphics library | 13.2 |
| 15 | C compiler | 12, 13.3 |
| 16 | GPU rendering | 14 |
| 17 | CPython (to be re-evaluated) | 12, 13.1; pygame: 14 |

The libc port only depends on milestones 6 to 9, so it can move ahead of 10 and
11 if a real libc becomes the priority. Filesystem milestones 8 and 9 do not
depend on the scheduler: filesystem calls remain serial under the big kernel
lock. SD backends can register through 8.1 when available; SD write enablement
remains separate. USB mass storage needs the core-0 I/O worker after 7.5.
Track B delivery and verification are recorded in `filesystem-plan.md`.

Milestones 13 to 17 (agreed 2026-12-16) are taken in order. Their steps below
are outlines: each milestone gets its detailed plan when it starts. Milestone
11 is still open and, like the hardware fixes listed under milestone 13, can be
taken between them. The GUI and networking come after; see "Later" below.

## Milestone 6 – Kernel heap and user memory

Before this milestone the kernel `operator new` (and Circle's `malloc`, which
wraps it) handed out whole pages, so a 16-byte allocation cost 4 KB, and each
task gets a fixed 64 KB `sbrk` heap. Every later milestone needs small,
freeable kernel objects.

1. **Kernel heap** (done): `kmalloc`/`kmalloc_aligned`/`kfree` in
   `src/mm/kmalloc.c`. One-page slabs in nine size classes (64 to 1344 bytes,
   all multiples of 64, so blocks never share a cache line and DMA cache
   maintenance stays safe for Circle); larger or over-aligned requests take
   page runs. Each page starts with a 64-byte header found from the freed
   pointer, so no size is needed on free. Blocks come back zeroed; invalid and
   double frees are caught and counted. IRQ-safe by masking (Circle allocates
   in USB completion handlers), as is the frame allocator now. `operator new`
   (including `std::align_val_t`) and Circle's `malloc` use it. Host unit tests,
   a boot self-test, and the debug console's `heap` and `heaptest` commands,
   run by every QEMU smoke profile.
2. **User memory** (done): Amiga-style `alloc_pages(count)` /
   `free_pages(base)` syscalls (14 and 15) hand out zeroed page runs, recorded
   per task (`src/proc/user_mem.c`) so unfreed runs are reclaimed when the task
   is reaped. With VA == PA a contiguous break cannot grow reliably once
   neighbouring memory is taken, so `sbrk` was removed (number 3 is retired).
   `libk` provides `malloc`/`free`/`calloc`/`realloc`: TLSF over independent
   64 KB pools, with blocks over 256 KB on their own page runs and one empty
   pool cached. Host tests cover the allocator and the run records; the
   repeated `allocprobe` smoke profile checks that the kernel gets every page
   back. Note that user memory still came from the frame allocator's fixed
   pool (16 MB then, 128 MB since KoraCLI step 5a, for display-sized
   screens) until step 13.1.

## Milestone 7 – Scheduler, SMP and threads

Goal: preemptive multitasking and threads on all cores. Locking follows Linux
2.0 (one big kernel lock); scheduling follows a hybrid of SMP and TempleOS's
explicit per-core placement.

**Design decisions**

- **One big kernel lock (BKL)**, taken on kernel entry from EL0 and released on
  return to EL0 and whenever a task sleeps. User programs run in parallel on all
  cores; the kernel itself is effectively single-threaded.
- **Fine-grained kernel locking is an explicit non-goal.** Smaller locks are
  added only where they are required for correctness (interrupt-shared data,
  below), not for scalability.
- **The kernel is not preemptible**: task switches happen on return to EL0 or
  when a task blocks. Kernel code never needs to defend against being switched
  out halfway through.
- **All device interrupts and all Circle code stay on core 0.** Circle's
  critical sections only mask interrupts on the local core, so it must never run
  elsewhere.
- **Interrupt handlers never take the BKL.** Data shared between handlers and
  the rest of the kernel (tty ring buffers, VirtIO input, timer state) is
  protected by small IRQ-safe spinlocks, because masking local interrupts on
  core N does not stop a handler running on core 0.
- **FP/SIMD state is context switched** (lazily, on first FP use after a
  switch). Today it is not saved at all because nothing in EL0 uses it.
- **`Forbid()`/`Permit()` syscalls** let a program take and release the BKL from
  EL0, so the user/developer can safely poke kernel structures while other cores
  run.
- Inter-processor interrupts are deferred: an idle core picks up new work on its
  next own timer tick.

**Scheduling model (hybrid, inspired by TempleOS)**

KoraOS is not a server OS balancing many similar requests. The expected
workload is a program that spawns a number of unbalanced sub-processes or
threads, with the user/developer deciding where work runs. So placement is
explicit and predictable rather than automatically balanced.

- **Per-core run queues, no migration.** A task stays for life on the core it
  was started on. Each run queue has its own IRQ-safe spinlock, because
  wakeups come from interrupt handlers on core 0 (which never take the BKL).
- **Placement happens once, at spawn.** By default a new task goes to the
  least-loaded core, so independent programs still spread across cores.
- **Explicit pinning.** `spawn` and `thread_create` take an optional core
  number; the shell exposes it too.
- **No work stealing** at first. If imbalance turns out to matter, "an idle core
  steals a runnable task" can be added later as a small, separate change.
- Unlike TempleOS, the kernel is not confined to core 0: any core can make
  syscalls under the BKL. Only interrupts and Circle are pinned to core 0.

**Threads**

The flat address space makes threads cheap: a thread is a task that shares its
process's image, heap and file table and has its own user and kernel stacks.
There is no page-table sharing to manage.

- A process lives until its last thread exits; its resources are freed then.
- Process exit marks the remaining threads killed; each one dies on its next
  kernel entry or timer tick on its own core, so no IPI is needed.
- On top of threads, `libk` provides a TempleOS-style job API: queue a function
  to a core and collect its result later.
- The same primitive backs `pthread` in the libc port (milestone 12).

**PRs**

1. **Task model rewrite** (done): 16 KB per-task kernel stacks with the EL0
   trap frame at the top, `cpu_switch` and `ret_to_user` replacing the nested
   `enter_user`/`kernel_return` model, the boot thread as task 0, and a
   minimal round-robin `schedule()`; spawn is create plus wait. Lazy FP/SIMD
   switching through CPACR traps. Circle is now built integer-only (one
   guarded edit in its `string.cpp`), and `tests/check-kernel-fp.py` keeps
   every kernel object free of FP/SIMD use, so interrupt handlers cannot
   clobber task registers. `fpprobe` and the `tasks` console command are
   tested in every smoke profile. Still cooperative and single-core.
2. **Preemption and sleeping** (done): the tick requests a reschedule, taken
   on every return to EL0 (10 ms round-robin slices). Wait queues; console
   `read` sleeps and is woken by the UART, VirtIO input and USB keyboard
   interrupts. `msleep(ms)` (syscall 16), `spawn` flags (`SPAWN_NOWAIT`) and
   `wait(pid, &code, flags)` (pid -1, `WNOHANG`); orphans are reaped by the
   kernel. The shell runs `cmd &` in the background and reports finished jobs
   at the next prompt. EL0 can read the virtual counter (`uptime_us()`).
3. **Locks and per-CPU data** (done): spinlocks on ARMv8.0 exclusives with
   IRQ-save variants and self-checks (recursion, foreign unlock, switching with
   a lock held), per-CPU data via `TPIDR_EL1`, the BKL (taken on entry from
   EL0, dropped while sleeping, never in interrupts) and `forbid()`/`permit()`
   (syscalls 17/18, Amiga semantics: no preemption while forbidden). The
   interrupt-masking audit converted `tty.c`, `virtio_input.c`, `irq.c`, the
   heap, the frame allocator and the scheduler to spinlocks; `mmu.c` keeps a
   local mask and now broadcasts its TLB invalidation; Circle stays
   single-core on core 0. A locked `printf` with a panic bypass, and
   `panic()`. Lock order and rules: `docs/locking.md`. Still one core.
4. **Secondary core bring-up** (done): PSCI `CPU_ON` on virt (`hvc` or `smc`
   from the device tree), the firmware spin table on Pi 3/Pi 4. Per-core stack,
   EL1 drop, shared MMU tables (MMU and caches on before touching any lock or
   shared data), vector table, idle task, per-core timer and per-core interrupt
   controller setup (GIC CPU interface; BCM local controller on Pi 3). Cores
   idle in `wfi`. Circle is configured single-core and stays on core 0. The
   boot line names the build's git commit. `docs/smp.md`.
   Then, as a virt-only step: a GICv3 driver (picked from the device tree)
   and `--accel hvf`, so virt runs on an Apple Silicon Mac's own cores, truly
   in parallel with weak memory ordering, for the scheduling PRs below.
5. **Per-core scheduling and placement** (done): each task stays on one core
   for life; least-loaded placement at spawn (`sched_place`, host-tested), or
   `SPAWN_CORE(n)` in `spawn`'s flags and `cmd args @N` in the shell; every
   core schedules its own tasks with its own tick and has an idle task (core 0
   too); `/bin/ps` over a `task_info` syscall (19). One IRQ-safe scheduler lock
   rather than one per queue: wake-ups cross cores constantly and the BKL
   serializes the kernel anyway. All device interrupts stay on core 0; idle
   cores pick up work on their tick. Exited tasks are reaped only once off
   their core's stack (`on_cpu`).
6. **Threads and jobs** (done): processes split from threads (`struct
   process`: image, page runs, cwd, fd table, parent, exit code; up to 16
   processes and 32 tasks). `thread_create(fn, arg, core)` (syscall 20 with a
   libk start stub), `thread_exit` (21), `thread_join` (22) and `kill(pid)`
   (23, also a shell builtin). Process exit and kill mark the other threads
   killed; each dies on its next kernel entry or return to EL0 on its own
   core, and blocked ones are woken to give up their call, so no IPI is
   needed. libk gets a `mutex_t`, a thread-safe `malloc`, and the TempleOS-
   style job API (`job_queue`, `job_result`), one thread per job. `ps` shows
   threads (TID). `threadprobe` smoke steps and a pthread-driven host test of
   the mutex, heap and jobs.
7. **Userland and CI** (done): atomics in `libk` (`atomic_get`/`set`/`add`/
   `swap`/`cas`, named clear of C11's), `sysinfo` (syscall 24: cores online,
   tick, pages, task counts). `jobdemo` renders a fixed-point Mandelbrot as
   one job, then one job per core, and reports the speedup; `pindemo` drives
   unbalanced worker processes pinned by hand (a heavy one alone, light ones
   sharing a core, all finishing together). The run queue's round robin and
   the sleep rounding move into host-tested helpers next to `sched_place`.
   The smoke test's `--stress N` repeats the thread, kill and demo steps; the
   four-core virt profiles (GICv2/v3, EL1/EL2) and raspi3b run it in CI.

Milestone 7 is complete. A known cost of deferring IPIs was that a thread
created for, or woken on, an idle core started on that core's next tick, so
short parallel jobs lost up to 10 ms at start and at join, and every message
between tasks on different cores waited up to a tick each way. KoraCLI's
pipes (step 8b2) made it matter: 100 KB through `cat | cat` took over 90 s
across a Pi 3's cores, against 7.8 s on one, so a follow-up added them:

8. **Reschedule IPIs** (in progress, #166): a wake-up for another core sends it an
   inter-processor interrupt (SGI 0 on the GICv2, GICv3 and the Pi 4's
   GIC-400; mailbox 0 of the BCM2836 local controller on the Pi 3), so an
   idle core runs the woken task at once and a busy one switches on its way
   back to EL0. One IPI per core in flight; sent under the scheduler lock,
   taking no lock. `wakeprobe` measures port round trips across cores in the
   smoke test. `docs/smp.md`.

**Risk**: PR 4 on real Pi 4 hardware is the least predictable step; QEMU does
not reproduce every hardware or memory-ordering behaviour.

## Milestone 8 – Volumes and namespace

AmigaDOS-style addressing of storage, instead of mounting everything under one
Unix root.

**Design decisions**

- **Device names** (`df0:`, `df1:`, and so on) use one slot sequence across
  ramdisk, VirtIO, SD and USB; one per mountable partition, not per physical disk. **Volume names** (for example `boot:`,
  `extras:`) come from the FAT volume label and follow the medium wherever it is
  attached. Both are matched case-insensitively; a device name always works,
  even when two media share a label.
- Typing `name:` alone in the shell changes the current directory to the root
  of that device or volume.
- Paths use `/` as the separator and `..` for the parent. A path starting with
  `/` is relative to the root of the **current volume** (like `\` on DOS
  drives), so POSIX-style code using `/bin/...` keeps working.
- **Assigns**: logical names such as `sys:` (the boot volume) and `c:` (the
  command directory, initially `sys:bin`). `spawn` searches `c:` instead of the
  hardcoded `/bin`.
- **Current directory**: each task inherits its parent's cwd. `getcwd` uses a
  unique volume label when it resolves back to the same root, otherwise the
  device name. The shell listing command is `volumes`. There is no synthetic
  unified tree (`/<volume>/...`).

**PRs**

1. **Block device registry and partitions**: multiple `blkdev_t` instances
   instead of one active device; MBR partition parsing; ramdisk and VirtIO
   register through it.
2. **Multi-volume FAT32 and resolver**: per-volume FAT32 state (allocated from
   the kernel heap), a volume registry with device and label names, a path
   resolver handling `name:path`, per-task current directory, `chdir`/`getcwd`
   syscalls.
3. **Shell and assigns**: `name:` as a directory change, `cd`, `pwd`, a command
   listing devices and volumes, assigns (`sys:`, `c:`), program lookup through
   `c:`.

## Milestone 9 – FAT32 write

Developed and tested on virt with VirtIO block, which already supports writes,
against scratch images. Never against a card that holds firmware until proven.

1. **Sector cache and data writes**: a small write-back sector cache, cluster
   allocation and freeing, writing and appending to existing files, truncate,
   FSInfo updates.
2. **Namespace operations**: create, unlink, `mkdir`, `rmdir`, rename; long
   filename and short-name alias generation.
3. **Sync and tools**: explicit sync, the volume dirty flag, write syscalls
   exposed to userland, `cp`/`rm`/`mkdir`/`mv` programs. CI runs `fsck.fat` (or
   `fsck_msdos`) on images after write tests, plus host unit tests on
   mtools-generated images.

## Milestone 10 – Storage drivers

1. **SD on Pi 3** (done): our own polled SDHCI driver for the Arasan
   controller (`src/drivers/sdhci.c`) under the `blkdev_t` seam, rather than
   Circle's: Circle code stays on core 0, while ours runs in any task under the
   BKL, and its SDHCI core carries over to EMMC2. GPIO 48-53 move from SDHOST
   to the Arasan controller; SDSC and SDHC/SDXC cards, 4-bit bus at 25 MHz,
   multi-block reads and writes. Writes only with `--storage-writable` (the default
   since 13.3, `--storage-read-only` to turn them off). QEMU raspi3b
   tests read a standard and a high-capacity scratch card and write one,
   checked with fsck and mtools on the host.
2. **SD on Pi 4** (done): the same driver on EMMC2 (`PBASE + 0x340000`,
   mailbox clock 12), with no pin routing: the Pi 4's slot is wired to it.
   QEMU's raspi4b models EMMC2 (the card has to be attached to its bus
   explicitly); the `qemu_raspi4b` target (its own PR) keeps the Pi 4 kernel,
   EMMC2 included, tested in CI.
3. **USB mass storage** (done) through Circle's existing mass storage class
   driver, on the Pi 3's DWC2 and the Pi 4's xHCI. Filesystem calls reach it
   from tasks on any core, so Circle now runs in its multi-core mode (USB
   interrupts stay on core 0). Drives share the SD card's write switch
   (`--storage-writable`); a read-ahead window softens the FAT32 layer's
   single-sector transfers. QEMU raspi3b models the DWC2, so CI reads and
   writes a scratch USB drive. Follow-up: multi-sector transfers in the FAT32
   layer, which every drive would benefit from.

4. **Ramdisk** (done): optional and read-write, sized at build time
   (`./build.sh --ramdisk 16M`, up to `1G` and more on a Pi 4), laid out in RAM
   at boot from the used parts the kernel embeds. Without one, the kernel boots
   from the first volume with `/bin/init`, and the install puts the programs
   on the SD card.

SD and USB volumes mount read-only by default; writes are enabled explicitly
until milestone 9 has a track record on real cards.

## Milestone 11 – Hotplug

1. **USB plug and play**: drive Circle's plug-and-play updates from a kernel
   task on core 0; keyboards and mass storage can come and go. Volumes appear
   and disappear; open files on a removed volume return errors.
2. **HDMI hotplug**: detect connect/disconnect and re-initialise the
   framebuffer and console.

## Milestone 12 – libc port

A small native C library in `user/libc` rather than a port of musl, picolibc
or newlib: public headers are strictly ISO C, the OS API stays in libk, and
every syscall goes through one `__syscall()` entry that host tests replace
with a fake kernel. It builds on the milestone 6 allocator, milestone 7 FP
context switching and threads, milestone 8 current directory and milestone 9
writes. The kernel syscall ABI stays private. The steps, and the end goals
they serve (the koracli shell and MicroPython), are in `libc-plan.md`.

The existing user programs then move to the libc (the "Userland migration"
steps of `libc-plan.md`): libk keeps the KoraOS API and loses the helpers the
libc duplicates.

The rest of the ISO library followed (`<setjmp.h>`, `<signal.h>`, `<math.h>`
from musl's libm, the `scanf` family and `<time.h>`), again without touching
the kernel. A break a program can catch and a wall clock for `time()` are
the two parts that need it; they are described in `libc-plan.md` and wait
for the console work.

## Milestone 13 – Foundations for graphics and larger programs

Three limits that everything after this would run into.

1. **All the memory** (done, #176): the frame pool was a fixed 128 MB past the
   kernel, so a 1 GB Pi 3 left about 820 MB unused. It is now the RAM the board
   has, found at boot: on a Pi from the firmware (up to the GPU's share, then
   from 1 GB up to the peripherals on a larger Pi 4), on virt from the device
   tree. The first gigabyte is low memory, which every device reaches: the
   kernel, Circle and DMA buffers stay there, as an Amiga's did in chip
   memory, and programs get the RAM above it first. The ramdisk is taken from
   the pool. The MMU maps 4 GB, so an 8 GB Pi 4 uses just under half its RAM;
   more needs larger page tables and the system calls' pointer checks, when
   something asks for it.
2. **A tear-free display** (done): one framebuffer is written while it
   is shown. Two buffers and a flip at the vertical blank, with a signal the
   programs can wait for, so a game draws one frame per refresh. On virt,
   which has no vertical blank, a timer paces it. Three steps: (a) the
   kernel's two buffers, frames (the Pi's pixel valve interrupt, else a
   60 Hz timer), `display_flip` and the frame signal (done); (b) the screen
   manager draws into the buffer not shown and flips, so programs' screens no
   longer tear, and libscreen passes the frame signal on (done); (c) waiting
   for a frame in KoraCLI: `frame()` in Python, `WAIT` in both BASICs (done).
3. **Writable cards** (done): SD cards and USB drives were read-only unless
   the kernel was built with `--storage-writable`. Writes are now the
   default, so that programs, pictures and compiler output can be saved on
   a Pi. Two steps: (a) what is written reaches the
   card when it happens: a file written to is synced when it is closed (or
   its program ends), and a new directory, a removal or a rename before the
   call returns, so a card taken out at the prompt is whole and clean; a
   card found unclean at boot is reported and keeps its mark for a computer's
   check (done); (b) writes on by default, `--storage-read-only` (in the
   kernel's and kora's builds) to keep a card safe, tried on both Pis with
   SD cards and USB drives (done). A checker that repairs a card on KoraOS
   itself is userland #5.

Hardware fixes that fit between steps, from the kernel's issues: key repeat
(#37), keyboards behind a hub on the Pi 3 (#36), USB drive speed on the Pi 3
(#69), multi-sector FAT32 transfers (#68) and the Pi 4's SD clock (#73).

## Milestone 14 – Graphics library

A native C library for games and graphics, used by C programs, KoraCLI's
canvas, both BASICs and the emulators. It renders on the CPU first; the GPU
(milestone 16) comes in behind the same API.

**Design decisions**

- **The CPU renderer is the reference.** It runs everywhere, QEMU and CI
  included, and its pictures are what the GPU's are compared with. It stays
  when the GPU arrives.
- **Indexed colour is a screen type**, not only a canvas's: the program gives
  its screen 8-bit indexes and a palette, and changing a colour changes what
  is already on the screen without drawing it again. It grows out of
  `libscreen`'s `palette.c` and `screen_open_size`.
- **Pixels are stored whole (chunky), not in bitplanes.** Bitplanes are a
  picture format to convert from and a set of effects (plane masks, dual
  playfields as layers): no GPU draws into planes.
- **The triangle API is designed now**, against what both GPUs can do, so
  milestone 16 changes no program.
- **The library is `libgfx`**, in the kernel's SDK beside `libscreen`, plain
  C with no system calls but where it hands a picture to a screen, so most of
  it is checked by the host tests (each drawing against a known checksum).
- **Pixels keep their shape** (agreed 2026-12-22): a mode's 320x200 shows as
  4:3, as on the monitors of its time, though its pixels then come out a
  little uneven on a display they do not divide; a screen may ask for square
  pixels instead, sharp at a whole factor.
- **PNG is decoded by our own code** (agreed 2026-12-22), checked against the
  host's zlib in the tests: no vendored decoder.

**Steps** (detailed 2026-12-22; each a PR in each repository it touches, kora
last)

1. **Indexed screens and modes** (the screen manager changes: tried on both
   Pis before they merge).
   - (a) Indexed screens: a byte a pixel and a palette of 256 colours, both
     the program's, which the manager looks each pixel up in as it copies it;
     `screen_palette` changes colours and shows them at once, so colour
     cycling and fades cost the program nothing (`screen_open_indexed`,
     `gfxdemo palette`) (done).
   - (b) A table of modes: CGA, EGA, VGA, the Amiga's low and high
     resolutions, the C64, the ZX Spectrum and the BBC Micro's modes 0 to 2,
     each a size, a number of colours, its palette and its pixels' shape
     (`screen_open_mode`, `libscreen/modes.h`); the manager scales by the
     pixels' shape, which any screen can set (`screen_pixel_shape`), in whole
     blocks of the display's pixels where some are within a sixteenth of it.
     The PCs' modes are 4:3; the other machines', nearly square on a PAL
     television, are square, half or twice as wide (`gfxdemo modes`) (done).
2. **Drawing** (host tests and QEMU: merged on green).
   - (a) Surfaces of 8 or 32 bits, the program's or a screen's; clipping;
     lines, rectangles, circles and ellipses, filled polygons, flood fill
     (from `palette.c`); blits with a transparent colour and scaling; BBC
     BASIC's OR, AND and EOR.
   - (b) Text in the console's PSF2 fonts; BMP, PCX, IFF ILBM and PNG
     pictures.
3. **Sprites and layers**: (a) sprites with animation frames and collisions
   to the pixel; (b) tile maps, and layers that scroll and lie in front of
   or behind each other (the Amiga's dual playfields are two); (c) bitplanes
   converted, and their effects.
4. **3D on the CPU**: (a) a frame's triangles recorded in a list and drawn at
   its end, as both Pi GPUs need a whole frame before they draw, so
   milestone 16 changes no program; transforms, clipping, flat and smooth
   shading and a depth buffer, into 32-bit surfaces; (b) textures
   (perspective-correct, bilinear, transparent) and a 3D demo.
5. **Its users**: (a) KoraCLI's canvas drawn by the library instead of
   MicroPython's `framebuf`, a Python module for sprites and layers, the
   BASICs' words where their dialects have them; (b) the ZX Spectrum and C64
   emulators on indexed screens, and a demo game in C.

## Milestone 15 – C compiler

Compile and run C programs on KoraOS itself. Building KoraOS on KoraOS is not a
goal.

TinyCC is the candidate: small, written in C, with an AArch64 code generator
and (on its development branch) an assembler, under the LGPL. It hardly
optimises, so heavy pixel loops belong in the graphics library, which is
compiled on the host.

**PRs (outline)**

1. **The port**: TinyCC vendored and built with the SDK, producing a program
   that runs. The ELF loader applies only `R_AARCH64_RELATIVE` relocations: it
   learns the others TinyCC emits, or TinyCC is taught not to emit them.
2. **The SDK on the card**: the libc, libk, `libconsole`, `libscreen` and
   graphics library with their headers, and a `cc` command. Programs it builds
   declare a large stack by default: the 4 KB one has nothing below it to stop
   an overflow, and the SDK's limit on frame sizes is a check of the host's
   compiler.
3. **In KoraCLI**: compile and run from the prompt and the editor, errors that
   lead to their line, a chapter in the user guide with examples.

## Milestone 16 – GPU rendering

The graphics library on the Pi's 3D hardware: shaded and textured triangles,
and sprites and layers drawn as triangles.

The two boards have different GPUs, hence two drivers:

| | Pi 4 (VideoCore VI) | Pi 3 (VideoCore IV) |
|---|---|---|
| Documentation | None public | Broadcom's 3D architecture guide, which is known to have mistakes |
| Mesa driver (MIT) | `v3d` | `vc4` |
| Linux kernel driver | GPL-2.0-or-later: usable | Mixed: MIT files are usable, GPL-2.0-only ones (`vc4_regs.h`, `vc4_v3d.c`) are not |

**Design decisions**

- **The Pi 4 first**, with the Pi 3 on the CPU renderer until its own driver
  is done. Its kernel driver is code KoraOS can use.
- **Mesa is the reference for both.** On the Pi 3 every register, packet and
  instruction encoding taken from Broadcom's guide is checked against Mesa's
  `vc4` before it is relied on.
- **Our own API, no Vulkan or OpenGL.** A Pi 3 cannot do Vulkan, and either
  one in practice means porting Mesa (C++, POSIX threads, a shader compiler).
  Shaders are compiled on the host at first, a fixed set shipped with the
  library. OpenGL ES is looked at again if milestone 17 brings the POSIX layer
  that Mesa needs too.
- **Licences are checked file by file** and recorded in `PROVENANCE.md` and
  `CREDITS.md`.

**PRs (outline)**

1. **Pi 4 bring-up**: power and clocks, the GPU's MMU over the flat memory
   map, a job submitted and its interrupt, a cleared picture read back.
2. **Pi 4 triangles**: binning and rendering, the first shaders, textures, a
   depth buffer.
3. **The library on it**: the GPU renderer behind milestone 14's API, chosen
   at run time, the CPU's where there is none.
4. **Pi 3**: the same three steps on VideoCore IV.
5. **Display planes** (an experiment): the display hardware scales and blends
   layers itself, close to hardware sprites. It lists a palette format, which
   Linux does not use, so it has to be tried.

**Testing**: QEMU is not expected to run either GPU, so every step needs a real
Pi and waits for a hardware test before it is merged. A self-test draws known
scenes, reads them back and compares them with the CPU renderer's.

## Milestone 17 – CPython (to be re-evaluated)

A port of the main Python, for its whole language and library and for modules
such as rich and pygame. It is the largest port here and may turn out not to be
needed: **whether to do it is decided when milestone 16 is done.**

If it goes ahead, it starts as a `python` program beside MicroPython, which
stays KoraCLI's. Both are then measured (start-up time, memory, speed of the
BASICs) before deciding whether CPython replaces MicroPython, the long-term
aim.

- **What it needs**: threads, wide characters, locales, a wall clock, `fstat`
  and exact error codes, none of which the libc has (`libc-plan.md` leaves
  CPython out of its scope; that changes with the decision).
- **What carries over**: most of KoraCLI's Python. Its C modules (`_kora`,
  `_canvas`) are written against MicroPython's API and are redone.
- **Modules**: rich is Python only. pygame needs SDL2 on the graphics library,
  which C games could use too, and its C extensions linked into the program:
  KoraOS has no dynamic loading.

## Later

- **A GUI**: a screen's program should be able to run in a window instead. The
  open question is the design of the user experience (Intuition, GEM, RISC OS,
  OS/2, the Windows versions), more than the technique. It builds on milestone
  14.
- **Networking**: left out on purpose for now. The drivers are within reach
  (Circle has them), but an open machine without memory protection on a network
  is a security question to answer first.

## Console and screen (proposal, no milestone number yet)

The terminal leaves the kernel, on the AmigaOS model (`console.device` plus
the `CON:` handler): the kernel keeps the hardware, an input event queue,
message ports and a boot and panic text fallback; a console library in user
space holds the escape parser, the cell grid, the renderer and the fonts; a
screen manager task owns the screen and lets programs open full-size
screens, Amiga style; console clients on those screens (the shell first)
host the console instances programs use as stdin and stdout. It is the base
for koracli and for an optional GUI.
The design, its five steps and its open decisions are in `console-plan.md`.
Step 1 is done: keyboards post key events to a kernel queue, and a temporary
adapter turns them back into the bytes the terminal reads. Step 2 is done:
the terminal is the console library `user/libconsole`, built into the kernel
and linked by user programs. Step 3 is done: message ports (3a), and
standard handles with shell redirection (3b). Step 4, the screen manager, is
four PRs; 4a is done: signals, so a thread waits on several ports, its
children and other threads at once. 4b1 gives a program the input queue and
the screen, taken back at its end, a signal at any process's end and the
debug console's `keylog`; 4b2 is the screen manager itself (`screens`, with
libscreen for its clients and Meta+M), done; 4c the console handler with
line editing (4c1) and the shell as its first client (4c2).

## KoraCLI (no milestone number yet)

The shell the machine starts in, built on the console and screen work:
Python (MicroPython), two BASIC dialects and OS commands at one prompt, on a
screen of its own. What it is: `koracli-spec.md`; its steps (MicroPython
first, then the console's new parts, then KoraCLI replacing the shell):
`koracli-plan.md`; its user reference: `docs/koracli.md`.

## QEMU virt development platform

An independent AArch64 virt target supports platform discovery, PL011/GICv2,
generic timer, ramfb, VirtIO MMIO block storage and keyboard. It preserves the
Pi hardware and raspi3b targets and runs the existing FAT32/EL0 environment.
See `virt-plan.md` for the completed PR bundles and validation. Automated
profiles cover embedded/external rootfs, graphics/serial, RAM sizes, EL2 entry,
and repeated allocation/process lifetime. It is the primary development target
for milestones 6 to 9 and 12.
