# The ZX Spectrum

KoraOS comes with a ZX Spectrum: `gozx`, a 48K PAL Spectrum built on the
Fuse emulator. It opens a screen of its own beside KoraCLI's, so you can type
a program into the Spectrum, load a game, and switch back to KoraOS at any
time.

## Start it

Type `!gozx` in Python or BASIC mode, or `gozx` in OS mode. The Spectrum
starts, says what Spectrums always said, and waits for a keyword:

![The 48K Spectrum's start-up message](images/zx-boot.png)

| Key | What it does |
|---|---|
| Meta+M | Switches between the Spectrum and KoraCLI (Meta is Command on a Mac keyboard, the Windows key on a PC's) |
| Escape | Closes the Spectrum and goes back to KoraCLI |

KoraCLI keeps working while the Spectrum runs: press Meta+M, use KoraCLI, and
press Meta+M again to come back to the Spectrum where you left it.

## The keyboard

The Spectrum had fewer keys than your keyboard, and two shifts:

| Your key | The Spectrum's |
|---|---|
| Shift | CAPS SHIFT: capital letters, and the commands in white on the keys (DELETE, EDIT, the arrows) |
| Ctrl | SYMBOL SHIFT: the symbols and words in red on the keys (`"` is Ctrl+P, `:` is Ctrl+Z, `=` is Ctrl+L) |
| Shift and Ctrl together | Extended mode, for the words in green and red above and below the keys |
| Shift+Space | BREAK: stops a program |
| Backspace, the arrow keys | DELETE, and moving the cursor |

The 48K Spectrum does not take words letter by letter. Each keyword is a key,
and the flashing cursor tells you what the next key will give:

- **K**, at the start of a line or after `:`, takes a command: P gives
  `PRINT`, F gives `FOR`, B gives `BORDER`.
- **L** takes letters and numbers, and with Ctrl the red words: Ctrl+F gives
  `TO`, Ctrl+D gives `STEP`, Ctrl+I gives `AT`.
- **E**, after Shift and Ctrl together, takes the green words over the keys
  (R gives `INT`), and with Ctrl the red ones under them: Ctrl+X gives `INK`,
  Ctrl+C gives `PAPER`.

A picture of the 48K Spectrum's keyboard helps a lot here: every keyword
is printed on its key, in the colour that says which mode gives it.

## Type a program

This program draws a fan of yellow lines on blue, and a title over it:

```basic
10 BORDER 1: PAPER 1: INK 6: CLS
20 FOR x=0 TO 255 STEP 5
30 PLOT x,0: DRAW 255-2*x,175
40 NEXT x
50 PRINT AT 10,9; PAPER 2; INK 7;" ZX Spectrum "
```

Type it key by key. Line 10, for example, is:

| You see | You press |
|---|---|
| `10` | 1, 0 |
| `BORDER` | B (the cursor is K) |
| `1:` | 1, Ctrl+Z |
| `PAPER` | Shift and Ctrl together, then Ctrl+C |
| `1:` | 1, Ctrl+Z |
| `INK` | Shift and Ctrl together, then Ctrl+X |
| `6:` | 6, Ctrl+Z |
| `CLS` | V (the cursor is K again after `:`) |
| | Enter |

In line 20, `FOR` is F, `=` is Ctrl+L, `TO` is Ctrl+F and `STEP` is Ctrl+D.
In line 30, `PLOT` is Q, `,` is Ctrl+N, `DRAW` is W, `-` is Ctrl+J and `*`
is Ctrl+B. `NEXT` is N, `PRINT` is P, `AT` is Ctrl+I, `;` is Ctrl+O, and the
quotes are Ctrl+P. Inside the quotes, letters are letters again (Shift for
capitals).

The Spectrum checks each line when you press Enter: a line with a mistake
stays at the bottom with a flashing `?` where the problem is. Each line that
goes in joins the listing at the top:

![The program typed in](images/zx-program.png)

The Spectrum splits long lines at the edge of its 32 columns, so `CLS` comes
out as `C` and `LS`: that is only how it shows them.

## Run it

Press R (`RUN`, as the cursor is K) and Enter:

![The program drawing its fan of lines](images/zx-run.png)

- **10** sets the border, the paper (the background) and the ink to blue,
  blue and yellow, and clears the screen.
- **20 to 40** go along the bottom of the screen, 256 pixels wide, every 5
  pixels. `PLOT` puts a dot at the bottom, and `DRAW` draws a line from it,
  by so far across and 175 up: to the matching place at the top on the
  other side.
- **50** prints at row 10, column 9, white on red. `PAPER` and `INK` inside
  `PRINT` change the colours for that print only.

At the bottom, `0 OK, 50:1` means the program ended without a problem, at
line 50's first statement. Press a key to get the listing back.

## ROMs

The Spectrum's BASIC is its ROM: 16 KB of Sinclair's code that `gozx` needs
to run.

**The original 48K ROM** is the one `gozx` starts with. Its copyright
belongs to Amstrad, which kindly allows it to be given away with emulators,
free of charge and with its copyright message kept. KoraOS uses it on those
terms. The notice is in the emulator's repository:
[firmware/README.md](https://github.com/kora-os/emulator-zx/blob/main/firmware/README.md),
and Fuse's
[README.copyright](https://github.com/kora-os/emulator-zx/blob/main/vendor/fuse/fuse/roms/README.copyright).

**OpenSE BASIC** is a free replacement, under the GPL, with its source in the
same place. `gozx --rom opense` starts with it:

![OpenSE BASIC's start-up message](images/zx-opense.png)

**Your own ROM**, any 16 KB ROM for the 48K Spectrum, goes in with its
path: `gozx --rom emulators:zx/roms/my.rom`.

## Games

`gozx` loads Spectrum programs at start-up, in three formats: tapes (`.tap`
and `.tzx`) and 48K snapshots (`.z80`). Give the file's name after the
command; a name without a path is looked for in the current directory, then
in `emulators:zx/images/`:

```text
!gozx manic_miner.z80
```

> **Only use games you own.** KoraOS comes with no games. To play one, you
> need a copy you are entitled to: the original tape or a digital copy you
> bought, or one its rights holder gives away. Copy its image to your disk
> yourself (see below).

Manic Miner starts at its title, with its tune (on a Pi; QEMU has no sound):

![Manic Miner's title screen](images/zx-manic-miner.png)

Press Enter to play. Jetpac shows its menu: press 5 to start.

![Jetpac's menu](images/zx-jetpac-menu.png)

![A game of Jetpac starting](images/zx-jetpac.png)

Games are played on the keyboard: their instructions or menu say which keys.
Joysticks are not emulated yet.

## Copy files to KoraOS

KoraOS reads the files from its own disk:

```text
emulators:zx/
├── gozx
├── images/    games: .tap, .tzx, .z80
└── roms/      ROMs of your own
```

**On a Raspberry Pi**, put the SD card in your computer and copy the files
into `emulators/zx/images/` (or `roms/`) on it.

**In QEMU**, copy them into the writable copy of the volume that
`./run.sh --writable` uses, with mtools, while QEMU is not running. From
kora:

```bash
mkdir -p build/run && cp build/userfs/koraos.img build/run/koraos.img
```

```bash
mcopy -i build/run/koraos.img ~/games/manic_miner.z80 ::/emulators/zx/images/
```

```bash
./run.sh --writable
```

The copy is kept between runs until the volume is rebuilt (`./build.sh`
makes it again from the new volume): copy your files again then.

## Next

The [Commodore 64](commodore-64.md), the other machine KoraOS comes with.
