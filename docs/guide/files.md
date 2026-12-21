# Files and volumes

KoraOS keeps files on FAT32 volumes, which any computer can read: the SD
card on a Pi, a USB drive, the disk QEMU gives it. Paths and names follow
the Amiga's: a volume or a name with a colon, then the path.

![Assigns, a directory, a file written from Python and read back](images/files.png)

## Volumes

`volumes` lists them. Each has a device name, `df0:`, `df1:` and so on, and
the label it was given when it was formatted (`koraos` for KoraOS's own).
Either one starts a path:

```text
df0:docs/notes.txt
koraos:docs/notes.txt
```

A path without a colon starts at the current directory, and one that starts
with `/` at the top of the current volume. `pwd` shows where you are.

## Assigns

An assign is a short name for a directory, as on the Amiga. `assign` lists
them:

| Assign | Where | What it is for |
|---|---|---|
| `sys:` | The volume KoraOS started from | Always there |
| `c:` | `sys:bin` | The commands: `ls` runs `c:ls` |
| `s:` | `sys:s` | KoraCLI's settings and startup file |
| `emulators:` | `sys:emulators` | The emulators and their programs |

`assign work sys:docs` makes one of your own, and `work:` on its own goes
there. `assign work` removes it again.

## Commands for files

In OS mode (or after `!` in Python and BASIC):

| Command | What it does |
|---|---|
| `dir [path]` | The files and directories, with their sizes |
| `ls [path]` | Just the names |
| `cd path` | Changes the current directory; `cd` alone or `pwd` shows it |
| `cat file` | Shows a file |
| `cp from to`, `mv from to` | Copies, or moves and renames |
| `rm file`, `mkdir dir`, `rmdir dir` | Removes a file, makes or removes a directory |
| `sync` | Writes everything still in memory to the disks |

Names may be long and use any letters (`résumé.txt`), as long as the font
has them; quote a name that has spaces: `cat "my notes.txt"`.

## From Python and BASIC

Python's `open()` reads and writes files with the same paths, and its `os`
module lists, renames and removes them; `kora.volumes()` and
`kora.assigns()` describe the disks. BASIC's `SAVE "NAME"` writes the
program to `NAME.BAS` in the current directory, and `LOAD "NAME"` reads it
back.

```python
f = open("hello.txt", "w")
f.write("Hello, KoraOS!\n")
f.close()
```

## Where you can save

- **On a Pi**, the SD card and USB drives can be written. The card also
  holds the Pi's boot files at its top (`config.txt`, `kernel8-*.img`,
  `start*.elf`, `fixup*.dat`, `bootcode.bin` and the `.dtb` files): leave
  those alone, or the Pi will not start.
  A kernel built with `./build.sh --storage-read-only` never writes to a
  card or a drive, and `SAVE` says `?WRITE ERROR` there.
- **In QEMU**, `./run.sh --writable` gives KoraOS a copy of its disk to
  write on, kept between runs. Plain `./run.sh` is read-only.
- **A ramdisk** can be written, but it lives in memory and is gone when the
  machine stops. QEMU's Pi machines (`./run.sh --target qemu_raspi3b`) run
  on one.

A file is on the disk as soon as the program that wrote it closes it (or
ends), and a new directory, a removal or a rename as soon as the command
returns: then a card can be taken out. `sync` (or `os.sync()` in Python) is
for a file a program still has open.

A card or drive taken out (or the power switched off) while something was
being written is reported when KoraOS starts:
`fat32: df1: (koraos) was not closed cleanly: check it on a computer`. It can
still be used, but check it on a computer when you can: Windows offers to
scan and fix it, macOS's Disk Utility has First Aid, and Linux has
`fsck.fat`.

## Next

Three programs to type in and save: [in Python](python.md), [in Classic
BASIC](classic-basic.md) and [in BBC BASIC](bbc-basic.md).
