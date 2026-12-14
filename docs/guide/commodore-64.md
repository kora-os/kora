# The Commodore 64

KoraOS's second machine is a Commodore 64: `go64`, a PAL C64 built on the
`chips` emulator. Like the [ZX Spectrum](zx-spectrum.md), it opens a screen of
its own beside KoraCLI's.

## Start it

Type `!go64` in Python or BASIC mode, or `go64` in OS mode:

![The C64 on the Open ROMs](images/c64-boot.png)

This is not quite the screen a Commodore 64 showed. The C64's BASIC and
operating system were Commodore's, in ROM, and they are still under
copyright. KoraOS comes instead with the **Open ROMs** of the MEGA65 project:
a free replacement (LGPL), written from scratch, with its source in the
emulator's repository
([firmware/open](https://github.com/kora-os/emulator-c64/tree/main/firmware/open)).
If you own Commodore's ROMs, `go64` uses them too (see [below](#commodores-roms)).

| Key | What it does |
|---|---|
| Meta+M | Switches between the C64 and KoraCLI (Meta is Command on a Mac keyboard, the Windows key on a PC's) |
| Escape | Closes the C64 and goes back to KoraCLI |

## The keyboard

Type as you would on your own keyboard: letters, digits and symbols are the
characters you type, whatever key the C64 had them on. Letters come out in
capitals, as on a C64. For the C64's own keys:

| Your key | The C64's |
|---|---|
| Tab | RUN/STOP: stops a program |
| Backspace, Insert | DEL and INST |
| Home, Shift+Home | HOME and CLR (clears the screen) |
| Page Up | RESTORE |
| Ctrl, Alt | CTRL and the Commodore key, for the colours and graphics on the keys |
| F1 to F8 | The C64's function keys |
| The arrow keys | The cursor keys |
| The numeric keypad | A joystick in port 2: 8, 4, 6 and 2 move, 7, 9, 1 and 3 move diagonally, 0, 5 and Enter fire |

`go64 --joystick 1` puts the joystick in port 1, for the games that read
that one.

## Type a program

The Open ROMs' BASIC is still young: it runs `PRINT`, `POKE` and `GOTO`, but
`FOR`, `IF` and the functions (`RND`, `CHR$` and the others) say
`?NOT IMPLEMENTED ERROR` for now. This program needs only what works:

```basic
10 POKE 53281,0
20 POKE 646,2: PRINT "KORAOS"
30 POKE 646,7: PRINT "ON THE"
40 POKE 646,13: PRINT "OPEN ROMS"
50 GOTO 20
```

Type each line and press Enter; `LIST` shows the program:

![The program and its listing](images/c64-program.png)

Type `RUN` and press Enter:

![The program printing in three colours](images/c64-run.png)

- **10** `POKE`s 0 (black) into 53281, the address of the screen's
  background colour. The C64's chips are set by writing to their addresses.
- **20 to 40** set the colour of the text that follows, at address 646: 2
  red, 7 yellow, 13 light green. Then each prints its word.
- **50** goes back to line 20, for ever.

Press Tab (RUN/STOP) to stop it: BASIC says where it was.

![BREAK IN 40, and READY](images/c64-stopped.png)

## Commodore's ROMs

If you have Commodore's ROMs under licence, `go64` runs them, and with them
the C64 is the one you remember. [C64 Forever](https://www.c64forever.com)
sells them, licensed, with its own emulator.

A ROM set is three files, named so and of these sizes:

| File | Size | What it is |
|---|---|---|
| `basic.rom` | 8192 bytes | BASIC V2 |
| `kernal.rom` | 8192 bytes | The KERNAL, the operating system |
| `chargen.rom` | 4096 bytes | The characters |

Put the three in a directory of their own under `emulators:c64/roms/`, for
example `commodore` (see [Copy files to KoraOS](#copy-files-to-koraos)), and
give it to `--rom`:

```text
!go64 --rom emulators:c64/roms/commodore
```

![The C64 on Commodore's ROMs](images/c64-commodore.png)

Now the whole of BASIC V2 is there, and with it the most famous line of
C64 BASIC, `10 PRINT CHR$(205.5+RND(1)); : GOTO 10`, here in colour:

```basic
10 PRINT CHR$(147);
20 POKE 646,RND(1)*15+1
30 PRINT CHR$(205.5+RND(1));
40 GOTO 20
```

![The maze drawing itself](images/c64-maze.png)

`CHR$(147)` clears the screen. 205 and 206 are the two diagonal lines among
the C64's characters, and `205.5+RND(1)` picks one or the other at random;
line 20 picks a colour from 1 to 15.

Under QEMU, the C64 can run slower than a real one, as here.

## Games

`go64` starts with a game from a `.prg` file, a `.d64` disk image or a
`.crt` cartridge. A name without a path is looked for in the current
directory, then in `emulators:c64/images/`.

> **Only use games you own.** KoraOS comes with no games. To play one, you
> need a copy you are entitled to: the original disk or a digital copy you
> bought, or one its rights holder gives away. Copy its image to your disk
> yourself (see below).

### Disks

From a `.prg` file or a disk, the program goes into memory once BASIC is
ready, and a BASIC program runs by itself. From a disk, that is the first
program on it, and the disk stays in drive 8 afterwards: when the game loads
its next part, it comes from the disk.

Bubble Bobble, for example, is one program on its disk:

```text
!go64 --rom emulators:c64/roms/commodore bubble_bobble.d64
```

![Bubble Bobble's title](images/c64-bubble-title.png)

Fire (0 on the keypad) goes on past its title screens, and 1, held a
moment, chooses one player. Then it is the keypad's turn:

![A game of Bubble Bobble](images/c64-bubble-play.png)

Games work best on Commodore's ROMs, which they were written for. Some run
on the Open ROMs as well.

With the disk in the drive, BASIC can read it as on a real C64. Press Tab
(RUN/STOP) to stop the program if it lets you, then list the disk and load
another program from it:

```basic
LOAD"$",8
LIST
LOAD"GAME",8,1
```

`LOAD"$",8` loads the disk's directory as if it were a program, and `LIST`
shows it: the disk's name, then each file with its size in blocks.
`LOAD"*",8,1` loads the first program, and in a name `?` stands for any
character and `*` for the rest of it.

The drive is a shortcut, not a 1541: it answers the C64's own `LOAD`.
Many games of the 1980s brought a fast loader of their own, which talks to
the drive directly; those still stop when they load. Nothing can be saved to
the disk yet, and tapes are not emulated.

### Cartridges

A cartridge is plugged in before the C64 starts, as on a real one, so the
game starts at once, without BASIC:

```text
!go64 galaxian.crt
```

![A game of Galaxian, from its cartridge](images/c64-galaxian.png)

Fire (0 on the keypad) starts Galaxian. Large cartridges hold more than the
C64 can see at once and switch between banks of their memory as the game
goes. `go64` switches them the ways Ocean's cartridges, Magic Desk's and
EasyFlash do, and runs the plain 8K and 16K ones. Wonder Boy's cartridge
switches its banks as Ocean's do; here it runs on the Open ROMs (F1 starts
it):

![A game of Wonder Boy](images/c64-wonder-boy.png)

A cartridge of another kind, such as Action Replay and the other freezers,
says so and does not start: `go64` names its type.

## Copy files to KoraOS

KoraOS reads the files from its own disk:

```text
emulators:c64/
├── go64
├── images/    programs, disks and cartridges: .prg, .d64, .crt
└── roms/
    ├── open/          the Open ROMs
    └── commodore/     Commodore's ROMs, if you have them
```

**On a Raspberry Pi**, put the SD card in your computer and copy the files
into `emulators/c64/images/`, or the ROMs into a new directory
`emulators/c64/roms/commodore/`.

**In QEMU**, copy them into the writable copy of the volume that
`./run.sh --writable` uses, with mtools, while QEMU is not running. From
kora, with your ROMs in `~/c64/roms` and your games in `~/c64/games`:

```bash
mkdir -p build/run && cp build/userfs/koraos.img build/run/koraos.img
```

```bash
mmd -i build/run/koraos.img ::/emulators/c64/roms/commodore
```

```bash
mcopy -i build/run/koraos.img ~/c64/roms/basic.rom ~/c64/roms/kernal.rom ~/c64/roms/chargen.rom ::/emulators/c64/roms/commodore/
```

```bash
mcopy -i build/run/koraos.img ~/c64/games/bubble_bobble.d64 ::/emulators/c64/images/
```

```bash
./run.sh --writable
```

The copy is kept between runs until the volume is rebuilt (`./build.sh`
makes it again from the new volume): copy your files again then.

## Next

Back to the [ZX Spectrum](zx-spectrum.md), or to the
[first steps](first-steps.md).
