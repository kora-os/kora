# A program in BBC BASIC: a sunburst

BBC BASIC was the BASIC of Acorn's BBC Micro and Archimedes, known for its
procedures and its fast graphics. This program fills the screen with
coloured rays and puts a sun in the middle, with a procedure and BBC
BASIC's triangle plot.

![The sunburst the program draws](images/bbc-run.png)

## Type it in

Press F4 for BASIC mode, and F4 again until the bottom bar says `BBC`; the
prompt is `>`. F4 switches dialect only while no program is in memory, so
if you typed in the [Classic BASIC](classic-basic.md) example, `SAVE` it
and type `NEW` first.

Type each line and press Enter:

```basic
10 REM SUNBURST
20 MODE 9
30 ORIGIN 640, 512
40 FOR A% = 0 TO 345 STEP 15
50 PROCray(A%, A% DIV 15 MOD 6 + 1)
60 NEXT
70 GCOL 0
80 CIRCLE FILL 0, 0, 230
90 GCOL 3
100 CIRCLE FILL 0, 0, 190
110 END
120 DEF PROCray(A%, C%)
130 GCOL C%
140 MOVE 0, 0
150 MOVE 820 * COS(RAD(A%)), 820 * SIN(RAD(A%))
160 PLOT 85, 820 * COS(RAD(A% + 15)), 820 * SIN(RAD(A% + 15))
170 ENDPROC
```

**Keywords are capitals in BBC BASIC.** A word in small letters is always a
name, so `ray` in `PROCray` is yours. `LIST` shows the program, its line
numbers lined up, and `SAVE "SUN"` keeps it in `SUN.BAS` (on a disk you can
write to: see [Files and volumes](files.md#where-you-can-save)):

![The listing, and the program saved](images/bbc-list.png)

## Run it

Type `RUN` or press F5. The canvas comes to the front with the sunburst;
any key brings KoraCLI back. `CHAIN "SUN"` loads the program and runs it in
one go.

## How it works

- **20** `MODE 9` opens a canvas of 320 by 256 pixels in 16 colours.
- **30** BBC BASIC measures the screen in graphics units: 1280 across and
  1024 up, whatever the mode, from the bottom left. `ORIGIN` moves (0, 0)
  to the middle.
- **40 to 60** draw 24 rays, one every 15 degrees. `A%` ends in `%`, so it
  holds whole numbers; `DIV` divides without a remainder, so the colour goes
  1, 2, 3, 4, 5, 6, 1... (red, green, yellow, blue, magenta, cyan).
- **120 to 170** are the procedure `PROCray`, called by line 50 with an
  angle and a colour. `GCOL` sets the colour to draw in. BBC BASIC keeps the
  last two points visited: `MOVE` visits the centre, then a point 820 units
  out at the angle, and `PLOT 85` fills the triangle between those two and a
  third, 15 degrees further round. 820 units reach past the corners, and
  what falls off the canvas is cut away.
- **70 to 100** draw a black disc and a yellow one inside it: the sun.
- **110** `END` stops the program before it runs into the procedure.

## Try

- Thinner rays: `STEP 5` in line 40, `A% DIV 5` in line 50 and `A% + 5` in
  line 160.
- Move the sun: `30 ORIGIN 640, 0` puts it on the horizon.
- `*CAT` lists the files in the current directory, as on a BBC Micro: a
  line that starts with `*` is an OS command.
- `HELP PLOT`, or F1 on a keyword, explains it.

BBC BASIC has much more: `REPEAT` and `UNTIL`, functions with `DEF FN`,
`LOCAL` variables, `VDU` codes and every `PLOT` shape. KoraCLI's reference
has [the details](https://koraos.org/docs/koracli/#bbc-basic).

## Next

The [ZX Spectrum](zx-spectrum.md) and the [Commodore 64](commodore-64.md):
the BASICs of two other machines of the time, running on KoraOS.
