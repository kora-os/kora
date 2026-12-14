# A program in Python: a spirograph

A spirograph draws the path of a pen fixed in a small wheel that rolls
inside a larger ring. With a few lines of Python and KoraCLI's canvas, you
can draw one in a second. This page assumes you have read [First
steps](first-steps.md).

![Three spirographs drawn by the program](images/python-result.png)

## Type it in

KoraCLI starts in Python mode. Type these lines one at a time, pressing
Enter after each:

```python
from math import sin, cos, pi
mode(512, 384)
```

The first line takes three things from Python's `math` module. The second
opens the canvas, a screen for graphics 512 pixels wide and 384 high, and
brings it to the front; press any key to come back to KoraCLI (the key is
typed at the prompt, so press one you would type anyway).

Now the function that draws. When you press Enter after the first line,
which ends with `:`, the prompt becomes `...` and KoraCLI indents the next
line for you. **Type each line without its indentation:** KoraCLI adds four
spaces inside the `def` and eight inside the `for`.

```python
def spiro(R, r, d, c, turns):
    k = (R - r) / r
    px, py = 256 + R - r + d, 192
    for i in range(1, 120 * turns + 1):
        t = i * 2 * pi / 120
        x = int(256 + (R - r) * cos(t) + d * cos(k * t))
        y = int(192 + (R - r) * sin(t) - d * sin(k * t))
        line(px, py, x, y, c)
        px, py = x, y
```

After the last line, press Enter twice: the empty lines end the block, and
Python learns the function. Your screen should look like this:

![The spirograph function typed at KoraCLI's prompt](images/python-code.png)

A mistake on a line is easiest to fix before you press Enter. If Python
says `SyntaxError` after the block, press PgUp: the whole block comes back
to edit.

## Run it

```python
spiro(170, 62, 62, 12, 31)
```

The canvas comes to the front and the red curve appears. Press a key to go
back, and add two more on top:

```python
spiro(120, 45, 45, 11, 3)
spiro(70, 26, 24, 14, 13)
```

## How it works

The wheel of radius `r` rolls inside a ring of radius `R`, and the pen is
`d` from the wheel's centre. As the wheel goes round the ring by an angle
`t`, its centre is at `(R - r) * cos(t), (R - r) * sin(t)`, and the wheel
itself turns by `k * t` the other way. Adding the two gives the pen's place.

- `x` and `y` are that place on the canvas, around its centre (256, 192),
  in whole pixels.
- `line()` joins it to the last place, `px, py`, in colour `c`.
- `120 * turns` steps make `turns` trips round the ring, 120 steps a trip.
  The curve closes after as many trips as `r` divided by the largest number
  that divides both `R` and `r`: 31 for 170 and 62.
- The colours are the VGA palette's: 12 light red, 11 light cyan, 14 yellow.

## Try

- Change `d`: a pen at the rim (`d` equal to `r`) draws sharp points, a pen
  near the centre soft waves.
- `cls()` clears the canvas; `colour(background=1)` and `cls()` make it blue.
- Try `spiro(150, 50, 80, 13, 1)`, then `spiro(150, 50, 80, 13, 3)`.

The canvas has more: `circle`, `rect`, `fill`, `text`, a palette of 256
colours and the mouse. `help(circle)` describes one, and KoraCLI's
reference has [the whole canvas](https://koraos.org/docs/koracli/#the-canvas).

## Next

The same canvas from BASIC: [Classic BASIC](classic-basic.md) and [BBC
BASIC](bbc-basic.md).
