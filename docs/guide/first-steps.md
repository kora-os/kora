# First steps

KoraOS starts straight into KoraCLI, a full-screen prompt where you type
Python, BASIC or an OS command and see the result at once, as on a home
computer of the 1980s. This page gets you to that prompt and shows what is
on the screen.

## Start KoraOS

**On a Raspberry Pi 3 or 4.** Build an SD card image with kora (see its
[README](https://github.com/kora-os/kora#quick-start) for the tools):

```sh
git clone --recurse-submodules https://github.com/kora-os/kora.git
cd kora
./build.sh --release --sd-image
```

Flash `build/koraos-boot.img` to a card with any SD card writer, put it in
the Pi, plug in an HDMI monitor and a USB keyboard, and switch on. A card
that already holds KoraOS can be updated in place instead: mount it on your
computer and run `./build.sh --release --install-to /path/to/the/card`.

**In QEMU, on your computer.** No Pi needed:

```sh
./build.sh
./run.sh
```

A window opens with KoraOS in it. `./run.sh --writable` keeps the files you
save from one run to the next (see [Files and volumes](files.md)).

## The screen

![KoraCLI's screen, with a line of Python, a line of BASIC and an OS command](images/koracli.png)

- **The top bar** says `KoraCLI`.
- **The text** in between is where you type and where answers appear. The
  prompt shows the mode: `>>>` is Python, which KoraCLI starts in.
- **The bottom bar** shows the mode on the left (`PY`, `BAS`, `BBC` or
  `OS`) and what the function keys do in it.

Nothing a program prints can overwrite the bars. Shift+PgUp and Shift+PgDn
scroll back through the last thousand lines.

Type a line and press Enter. In Python mode, try:

```python
print("Hello, world")
name = "KoraOS"
len(name)
```

An expression on its own, such as `len(name)`, shows its value.

## The function keys

| Key | What it does |
|---|---|
| F1 | Help on the word at the cursor, or an overview |
| F2 | OS mode, for commands; F2 again goes back |
| F3 | Python mode |
| F4 | BASIC mode; F4 again switches between Classic and BBC BASIC |
| F5 | `RUN` the BASIC program |
| F6, F7 | `SAVE` and `LOAD` it |
| F8 | `LIST` it |

[Modes](modes.md) explains the modes and how lines move between them.

A few more keys are worth knowing from the start:

| Key | What it does |
|---|---|
| Up, Down | The lines you typed before |
| ESC | Stops the Python or BASIC that is running |
| Ctrl+C | Stops a program, or drops the line you are typing |
| Meta+M | The next screen (Command+M on a Mac keyboard, Win+M on a PC one) |

## Help

Put the cursor on a word, or just after it, and press F1: its help opens in
a panel on the right, beside what you are typing. F1 again shows the next
page; ESC closes it.

![The help panel, open on the word circle](images/help-panel.png)

One entry covers a word in all three languages, so `circle` shows Python's
`circle()`, Classic BASIC's `CIRCLE` and BBC BASIC's together. You can
also ask in words: `help(circle)` in Python, `HELP CIRCLE` in BASIC, `help
circle` in OS mode; `help()`, `HELP` or `help` alone give an overview.

## Screens

KoraOS has screens, as the Amiga had: KoraCLI has one, and a program that
needs the whole display opens its own. Meta+M brings the next screen to the
front, and when a program ends you are back in KoraCLI. The graphics you
draw from Python or BASIC appear on a screen of their own too, the canvas:
any key brings KoraCLI back.

## Next

- [Modes](modes.md): Python, BASIC and OS mode, and how they work together.
- [Files and volumes](files.md): disks, paths and saving your work.
- Three small programs to type in: [in Python](python.md), [in Classic
  BASIC](classic-basic.md) and [in BBC BASIC](bbc-basic.md).
- Two machines from the 1980s, each on a screen of its own: the [ZX
  Spectrum](zx-spectrum.md) and the [Commodore 64](commodore-64.md).
- [KoraCLI's reference](https://koraos.org/docs/koracli/) has everything,
  mode by mode.
