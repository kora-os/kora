# User guide

KoraOS for the person in front of it: starting it, finding your way around
KoraCLI, and three small programs to type in. The site shows these pages at
[koraos.org/guide](https://koraos.org/guide/).

1. [First steps](first-steps.md): starting KoraOS, the screen, the keys, help.
2. [Modes](modes.md): Python, BASIC and OS mode, and lines between them.
3. [Files and volumes](files.md): disks, paths, assigns and saving.
4. [A program in Python](python.md): a spirograph on the canvas.
5. [A program in Classic BASIC](classic-basic.md): string art.
6. [A program in BBC BASIC](bbc-basic.md): a sunburst.

The pictures are KoraOS in QEMU, taken by `scripts/screenshots.py`, which
types each example into KoraCLI as a person would. When KoraCLI changes,
run it again (after `./build.sh`) and copy the pictures that changed from
`build/screenshots` to `images/`.
