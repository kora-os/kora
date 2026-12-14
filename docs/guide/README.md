# User guide

KoraOS for the person in front of it: starting it, finding your way around
KoraCLI, three small programs to type in, and the two machines KoraOS
emulates. The site shows these pages at
[koraos.org/guide](https://koraos.org/guide/).

1. [First steps](first-steps.md): starting KoraOS, the screen, the keys, help.
2. [Modes](modes.md): Python, BASIC and OS mode, and lines between them.
3. [Files and volumes](files.md): disks, paths, assigns and saving.
4. [A program in Python](python.md): a spirograph on the canvas.
5. [A program in Classic BASIC](classic-basic.md): string art.
6. [A program in BBC BASIC](bbc-basic.md): a sunburst.
7. [The ZX Spectrum](zx-spectrum.md): `gozx`, its keyboard, a program, ROMs and games.
8. [The Commodore 64](commodore-64.md): `go64`, the Open ROMs and Commodore's, a program and games.

The pictures are KoraOS in QEMU, taken by `scripts/screenshots.py`, which
types each example into KoraCLI as a person would. When KoraCLI changes,
run it again (after `./build.sh`) and copy the pictures that changed from
`build/screenshots` to `images/`.
