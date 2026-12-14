# A program in Classic BASIC: string art

String art is the pattern you get by joining nails on two sides of a corner
with straight threads: the threads draw a curve no single one of them
follows. This BASIC program draws it in two corners of a square, with a sun
in the middle. It uses Classic BASIC, KoraCLI's Commodore 64 dialect with
GW-BASIC's graphics.

![The string art the program draws](images/classic-run.png)

## Type it in

Press F4 for BASIC mode. The bottom bar says `BAS` and the screen says
`READY.` (if it says `BBC`, press F4 again for Classic BASIC). Type each
line and press Enter:

```basic
10 REM STRING ART
20 SCREEN 1
30 FOR I = 0 TO 190 STEP 10
40 C = I / 10 MOD 6 + 9
50 LINE (65 + I, 5)-(65, 195 - I), C
60 LINE (255 - I, 195)-(255, 5 + I), C
70 NEXT
80 CIRCLE (160, 100), 40, 15
90 PAINT (160, 100), 14, 15
```

Nothing happens yet: a line that starts with a number is stored in the
program, in number order. `LIST` (or F8) shows it, and `SAVE "ART"` (F6)
keeps it in a file, `ART.BAS`, on a disk you can write to (see [Files and
volumes](files.md#where-you-can-save)):

![The listing, and the program saved](images/classic-list.png)

To change a line, type it again with the same number; a number on its own
removes that line. Keywords may be typed in any case: `print` is `PRINT`.

## Run it

Type `RUN` or press F5. The canvas comes to the front with the drawing.
Press any key to come back to KoraCLI. `LOAD "ART"` (F7) brings the program
back another day.

## How it works

- **20** `SCREEN 1` opens the canvas at 320 by 200 pixels, the size of a
  Commodore 64's screen, (0, 0) at the top left.
- **30 to 70** are a loop: `I` goes from 0 to 190 in steps of 10, and the
  lines between `FOR` and `NEXT` run once for each value.
- **40** picks a colour from 9 to 14 for each thread: light blue, green,
  cyan, red, magenta and yellow, in turn. `MOD 6` is the remainder after
  dividing by 6.
- **50** is a thread in the top left corner, from a nail on the top edge
  (`65 + I` across) to one on the left edge (`195 - I` down). As the top
  nail moves right, the left one moves up, and the threads trace a curve.
- **60** does the same in the bottom right corner.
- **80** draws a white circle (colour 15), and **90** `PAINT`s its inside
  yellow (14) up to the white border.

## Try

- Make the threads finer: `STEP 5` in line 30 and `C = I / 5 MOD 6 + 9` in
  line 40.
- Fill the other two corners:

  ```basic
  62 LINE (65 + I, 195)-(65, 5 + I), C
  64 LINE (255 - I, 5)-(255, 195 - I), C
  ```

- `20 SCREEN 12` gives a 640 by 480 canvas, with finer pixels: the drawing
  stays in its top left until you scale the numbers up.
- `HELP LINE`, or F1 on a keyword, explains it.

Classic BASIC has more: `DRAW`'s little drawing language, `PALETTE`,
`SOUND`, `INPUT` and `GET` for the keyboard, `GOSUB` for subroutines.
KoraCLI's reference lists [all of it](https://koraos.org/docs/koracli/#classic-basic).

## Next

[BBC BASIC](bbc-basic.md), the other dialect, draws a sunburst.
