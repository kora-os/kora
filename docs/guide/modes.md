# Modes

KoraCLI speaks three languages: Python, BASIC (in two dialects) and the
commands of OS mode. You pick one with a function key and stay in it, and
every mode can borrow a line from the others.

![The same sum in Python, Classic BASIC and BBC BASIC, then OS mode](images/modes.png)

| Key | Mode | Bottom bar | Prompt |
|---|---|---|---|
| F3 | Python | `PY` | `>>>`, and `...` inside a block |
| F4 | Classic BASIC | `BAS` | `READY.` after each command, as on a Commodore 64 |
| F4 again | BBC BASIC | `BBC` | `>` |
| F2 | OS mode | `OS` | `$` |

In the picture, `print(2 + 2)` is Python. F4 goes to Classic BASIC, which
says `READY.`, and `PRINT 2 + 2` prints 4 there. F4 again switches to BBC
BASIC, which prints its numbers right-aligned. F2 goes to OS mode, where
`pwd` names the current directory.

## Python

KoraCLI's Python is MicroPython: the Python language, with its own small
library. Type a statement or an expression and press Enter. A line that ends
with `:` (a `def`, a `for`, an `if`) opens a block: the prompt becomes `...`
and KoraCLI indents the next lines for you. Two empty lines in a row end the
block and run it (Ctrl+Enter runs it at once).

## BASIC

BASIC comes in two dialects. **Classic BASIC** is a Commodore 64's, with
the graphics of GW-BASIC on a PC; **BBC BASIC** is the one of Acorn's BBC
Micro and Archimedes. F4 switches between them while no program is in
memory; `NEW` clears the program (`SAVE` it first if you want to keep it).

A line that starts with a number is a program line: it is stored, not run.
`LIST` shows the program and `RUN` runs it; any line without a number runs
at once. ESC stops a running program, and `CONT` carries on. There is more
in the BASIC examples: [Classic](classic-basic.md) and [BBC](bbc-basic.md).

## OS mode

OS mode runs commands: programs such as `ls`, `cat` and `cp`, and KoraCLI's
own such as `cd`, `dir`, `volumes` and `help`. `help` alone lists them all.

![OS mode: volumes and dir](images/os-mode.png)

OS mode is for commands only: it has no variables or loops. When you need
those, use Python, which can run commands too.

## Lines from another mode

In Python and BASIC mode the first character of a line can send it
elsewhere:

| The line starts with | It goes to | Example |
|---|---|---|
| `!` | OS mode, for this line | `!dir` |
| `%` | The other language, for this line | `%RUN` in Python, `%print(x)` in BASIC |
| A digit | The BASIC program, as a program line | `10 PRINT "HELLO"` |

So you can stay in Python and still list a directory with `!dir`, or run
the BASIC program with `%RUN`. One thing follows from the last row: in
Python mode, `2 + 2` is BASIC line 2, not a sum. Write `print(2 + 2)` or
`(2 + 2)`.

Python and BASIC share their variables, so a value set in one can be read in
the other: `name = "KoraOS"` in Python is `name$` in BASIC (BASIC puts `$`
on the names of strings). The first picture in [First
steps](first-steps.md) does just that.

Python can also keep a command's output: `files = !dir` gives a list of
files, and `files[0].name` is the first one's name.

## Next

[Files and volumes](files.md): where your files are, and how to save them.
