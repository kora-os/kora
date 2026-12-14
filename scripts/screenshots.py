#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Screenshots of KoraOS for the documentation: boot the qemu_virt build in
QEMU, type into KoraCLI through the debug console (as the smoke test does)
and save the display as PNG files, one boot per scene.

Usage: scripts/screenshots.py [--build-dir DIR] [--out DIR] [SCENE...]
Build first (./build.sh). With no SCENE, all of them; --list names them.
The pictures go to build/screenshots; copy the ones a page uses next to it
(docs/guide/images/ here, koracli's docs/images/).

Each scene boots a scratch copy of the volume, with KoraCLI's font set to
Spleen 12x24 in s:config.py so the text reads well when a page shrinks the
picture; the built volume is never written.

The emulator scenes type into the ZX Spectrum and the Commodore 64 through
QEMU's QMP, holding each key as a person would (the emulators scan their
keyboards once a frame). Their pictures are the machine's own screen, at
twice its size; the ones that move are animated PNGs. Some need ROMs and
games of your own, which go on the scratch disk only: --media DIR names
where they are, laid out as

    DIR/zx/games/manic_miner.z80, jetpac.z80
    DIR/c64/C64 BASIC ROM/basic.rom, kernal.rom, chargen.rom
    DIR/c64/games/bubble_bobble.d64, galaxian.crt, wonder_boy.crt

Without it, those scenes are skipped. Never copy these files into a
repository: the pictures are all that goes in.
"""

import argparse
import importlib.util
import json
import os
import re
import shutil
import socket
import struct
import subprocess
import sys
import tempfile
import time
import zlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG = 'config.font = "spleen-12x24"\n'

spec = importlib.util.spec_from_file_location("smoke", os.path.join(ROOT, "tests/run-qemu-smoke.py"))
smoke = importlib.util.module_from_spec(spec)
spec.loader.exec_module(smoke)


class Session:
    """A KoraCLI to type into, on a QEMU of its own."""

    def __init__(self, kernel, userfs, out, name, files=()):
        """FILES: (host path, volume path) pairs copied onto the scratch
        disk only, their directories made as needed."""
        self.out = out
        self.name = name
        self.work = tempfile.mkdtemp(prefix="shot-", dir=out)
        disk = os.path.join(self.work, "disk.img")
        shutil.copyfile(userfs, disk)
        config = os.path.join(self.work, "config.py")
        with open(config, "w") as f:
            f.write(CONFIG)
        subprocess.run(["mcopy", "-o", "-i", disk, config, "::/s/config.py"], check=True)
        for source, target in files:
            parts = target.strip("/").split("/")[:-1]
            for i in range(1, len(parts) + 1):
                subprocess.run(["mmd", "-i", disk, "::/" + "/".join(parts[:i])],
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            subprocess.run(["mcopy", "-o", "-i", disk, source, "::/" + target.strip("/")], check=True)
        self.qmp = os.path.join(self.work, "qmp.sock")
        extra = ["-qmp", "unix:%s,server=on,wait=off" % self.qmp,
                 "-device", "ramfb", "-device", "virtio-keyboard-device",
                 "-device", "virtio-mouse-device",
                 "-drive", "if=none,id=root,format=raw,file=%s,readonly=off" % disk,
                 "-device", "virtio-blk-device,drive=root"]
        self.q = smoke.Qemu("qemu-system-aarch64", kernel, self.work, "virt", "256M", extra, smp=4)
        self.q.expect(rb"KoraCLI on MicroPython [0-9.]+\. F1 for help\.", timeout=120)
        self.q.expect(rb">>> ")
        time.sleep(0.5)

    def type(self, text, wait=0.8):
        """Type TEXT and Enter; then wait for it to be done (WAIT seconds,
        or for a regex given as bytes)."""
        self.q.send(text + "\r")
        self.wait(wait)

    def lines(self, text, wait=0.4):
        for line in text.strip("\n").split("\n"):
            self.type(line, wait)

    def key(self, *names, wait=0.8):
        self.q.key(*names)
        self.wait(wait)

    def wait(self, until):
        if isinstance(until, bytes):
            self.q.expect(until, timeout=120)
            time.sleep(0.4)
        else:
            time.sleep(until)

    def grab(self):
        """The display now, as (width, height, rgb)."""
        ppm = os.path.join(self.work, "grab.ppm")
        if os.path.exists(ppm):
            os.remove(ppm)
        self.q.monitor("screendump grab.ppm")
        shot = smoke.read_ppm(ppm)
        os.remove(ppm)
        return shot

    def keys(self):
        """The keyboard through QMP: keys held for as long as asked."""
        if not hasattr(self, "_keys"):
            self._keys = Keys(self.qmp)
        return self._keys

    def shot(self, name=None):
        name = name or self.name
        self.q.screendump(name)
        shutil.move(os.path.join(self.work, name + ".png"), os.path.join(self.out, name + ".png"))
        print("ok   - %s.png" % name, flush=True)

    def close(self):
        if hasattr(self, "_keys"):
            self._keys.close()
        self.q.close()
        shutil.rmtree(self.work, ignore_errors=True)


# The scenes: each a function of a fresh Session, which takes its pictures.
# The programs are typed as a person would: KoraCLI indents a Python block
# itself, so its lines come without their indentation here.

def koracli(s):
    """The KoraCLI screen: a line of each language and an OS command."""
    s.type('name = "KoraOS"')
    s.type('print("Hello from", name, 2 ** 10)')
    s.type('10 PRINT "Hello from "; name$')
    s.type("%RUN")
    s.type("!ls")
    s.shot()


def help_panel(s):
    """F1 on a word: the help panel."""
    s.q.send("circle")
    s.key("f1")
    s.shot()


def modes(s):
    """The same sum in Python, both BASICs and OS mode."""
    s.type("print(2 + 2)")
    s.key("f4")
    s.type("PRINT 2 + 2")
    s.key("f4")
    s.type("PRINT 2 + 2")
    s.key("f2")
    s.type("pwd")
    s.shot()


def os_mode(s):
    """OS mode: the volumes and the boot volume's files."""
    s.key("f2")
    s.type("volumes")
    s.type("dir")
    s.shot()


def files(s):
    """Assigns, a directory, a file written from Python."""
    s.key("f2")
    s.type("assign")
    s.type("cd fonts")
    s.type("dir")
    s.type("mkdir sys:work")
    s.type("cd sys:work")
    s.key("f2")
    s.type('f = open("hello.txt", "w"); f.write("Hello, KoraOS!\\n"); f.close()')
    s.type("!dir")
    s.type("!cat hello.txt")
    s.type("print(kora.volumes())")
    s.shot()


def jobdemo(s):
    """The Mandelbrot set, one job per core."""
    s.key("f2")
    s.q.send("jobdemo\r")
    s.wait(rb"jobdemo: \d+x\d+")
    s.shot()


def termdemo(s):
    """The terminal's colours and attributes, in Spleen 8x16."""
    s.key("f2")
    s.type("font spleen-8x16")
    s.type("termdemo", wait=3)
    s.shot()


PYTHON = """
from math import sin, cos, pi
mode(512, 384)
def spiro(R, r, d, c, turns):
k = (R - r) / r
px, py = 256 + R - r + d, 192
for i in range(1, 120 * turns + 1):
t = i * 2 * pi / 120
x = int(256 + (R - r) * cos(t) + d * cos(k * t))
y = int(192 + (R - r) * sin(t) - d * sin(k * t))
line(px, py, x, y, c)
px, py = x, y
"""
SPIROS = "spiro(170, 62, 62, 12, 31); spiro(120, 45, 45, 11, 3); spiro(70, 26, 24, 14, 13)"


def python(s):
    """A spirograph in Python: the code typed, then the drawing."""
    s.lines(PYTHON)
    s.type("")
    s.type("")
    s.shot("python-code")
    s.type(SPIROS, wait=20)
    s.shot("python-result")


CLASSIC = """
10 REM STRING ART
20 SCREEN 1
30 FOR I = 0 TO 190 STEP 10
40 C = I / 10 MOD 6 + 9
50 LINE (65 + I, 5)-(65, 195 - I), C
60 LINE (255 - I, 195)-(255, 5 + I), C
70 NEXT
80 CIRCLE (160, 100), 40, 15
90 PAINT (160, 100), 14, 15
"""


def classic(s):
    """String art in Classic BASIC: the listing, saved, then the drawing."""
    s.key("f4")
    s.lines(CLASSIC)
    s.type("CLS")
    s.type("LIST")
    s.type('SAVE "ART"')
    s.shot("classic-list")
    s.type("RUN", wait=8)
    s.shot("classic-run")


BBC = """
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
"""


def bbc(s):
    """A sunburst in BBC BASIC: the listing, saved, then the drawing."""
    s.key("f4")
    s.key("f4")
    s.lines(BBC)
    s.type("CLS")
    s.type("LIST")
    s.type('SAVE "SUN"')
    s.shot("bbc-list")
    s.type("RUN", wait=8)
    s.shot("bbc-run")


# --- The emulators -------------------------------------------------------------------

class Keys:
    """QEMU's keyboard over QMP, its keys named as QEMU's qcodes."""

    def __init__(self, path):
        self.sock = socket.socket(socket.AF_UNIX)
        self.sock.connect(path)
        self.f = self.sock.makefile("rwb", buffering=0)
        json.loads(self.f.readline())
        self.execute({"execute": "qmp_capabilities"})

    def execute(self, message):
        self.f.write(json.dumps(message).encode() + b"\n")
        while True:
            answer = json.loads(self.f.readline())
            if "error" in answer:
                raise smoke.Failure("QMP: %s" % answer["error"])
            if "return" in answer:
                return answer["return"]

    def send(self, names, down):
        self.execute({"execute": "input-send-event", "arguments": {"events": [
            {"type": "key", "data": {"down": down, "key": {"type": "qcode", "data": name}}}
            for name in names]}})

    def press(self, *names, hold=0.06, gap=0.06):
        """Hold NAMES together for HOLD seconds, then let go."""
        self.send(names, True)
        time.sleep(hold)
        self.send(list(reversed(names)), False)
        time.sleep(gap)

    def type(self, text):
        """TEXT on a US keyboard: the C64 takes characters, not keys."""
        for ch in text:
            self.press(*us_keys(ch))

    def close(self):
        self.sock.close()


US_SHIFTED = dict(zip('~!@#$%^&*()_+{}|:"<>?', "`1234567890-=[]\\;',./"))
US_NAMES = {" ": "spc", "\n": "ret", "'": "apostrophe", ",": "comma", ".": "dot", ";": "semicolon",
            "=": "equal", "-": "minus", "/": "slash", "`": "grave_accent", "[": "bracket_left",
            "]": "bracket_right", "\\": "backslash"}


def us_keys(ch):
    if ch in US_SHIFTED:
        return ["shift", US_NAMES.get(US_SHIFTED[ch], US_SHIFTED[ch])]
    if ch.isalpha() and ch.isupper():
        return ["shift", ch.lower()]
    return [US_NAMES.get(ch, ch)]


# The Spectrum's 48K BASIC takes its keywords as keys, not letters: a
# command is one key at the start of a statement (the K cursor), the words in
# red under the keys come with Symbol Shift (Ctrl here), and the ones over and
# under them in Extended mode (Caps and Symbol Shift together, then the key,
# shifted for the lower ones). zx_keys turns a line as LIST shows it into
# those keys; its variables are in small letters, as the Spectrum shows them.
ZX_COMMANDS = {"PRINT": "p", "FOR": "f", "NEXT": "n", "PLOT": "q", "DRAW": "w", "BORDER": "b",
               "CLS": "v", "RUN": "r", "LIST": "k", "GO TO": "g", "GO SUB": "h", "REM": "e",
               "LET": "l", "PAUSE": "m", "RANDOMIZE": "t", "IF": "u", "INPUT": "i", "DIM": "d",
               "POKE": "o", "RETURN": "y", "NEW": "a", "CLEAR": "x", "SAVE": "s", "LOAD": "j"}
ZX_SYMBOL = {"TO": "f", "STEP": "d", "THEN": "g", "AT": "i", "AND": "y", "OR": "u", "NOT": "s",
             "STOP": "a", "<=": "q", "<>": "w", ">=": "e", "=": "l", '"': "p", ";": "o", ",": "n",
             ":": "z", "+": "k", "-": "j", "*": "b", "/": "v", "(": "8", ")": "9", "<": "r",
             ">": "t", "$": "4", ".": "m", "!": "1", "?": "c"}
ZX_EXTENDED = {"SIN": "q", "COS": "w", "TAN": "e", "INT": "r", "RND": "t", "STR$": "y", "CHR$": "u",
               "CODE": "i", "PEEK": "o", "TAB": "p", "READ": "a", "RESTORE": "s", "DATA": "d",
               "SGN": "f", "ABS": "g", "SQR": "h", "VAL": "j", "LEN": "k", "USR": "l", "LN": "z",
               "EXP": "x", "BIN": "b", "INKEY$": "n", "PI": "m"}
ZX_EXTENDED_SYMBOL = {"INK": "x", "PAPER": "c", "FLASH": "v", "BRIGHT": "b", "INVERSE": "m",
                      "OVER": "n", "BEEP": "z", "CIRCLE": "h"}
ZX_WORDS = sorted(list(ZX_COMMANDS) + list(ZX_SYMBOL) + list(ZX_EXTENDED) + list(ZX_EXTENDED_SYMBOL),
                  key=len, reverse=True)


def zx_keys(line):
    """The key presses (each a list of qcodes, or "E" for Extended mode)
    that enter LINE on a 48K Spectrum."""
    presses = []
    statement = True  # the K cursor: a command is one key
    i = 0
    quoted = False
    while i < len(line):
        ch = line[i]
        if quoted:
            if ch == '"':
                quoted = False
                presses.append(["ctrl", "p"])
            elif ch.isalpha():
                presses.append(["shift", ch.lower()] if ch.isupper() else [ch])
            elif ch == " ":
                presses.append(["spc"])
            elif ch in ZX_SYMBOL:
                presses.append(["ctrl", ZX_SYMBOL[ch]])
            else:
                presses.append([ch])
            i += 1
            continue
        if ch == " ":
            i += 1
            continue
        word = next((w for w in ZX_WORDS if line.startswith(w, i)), None)
        if word and (not word[0].isalpha() or not line[i + len(word):i + len(word) + 1].isalpha()):
            if word in ZX_COMMANDS and statement:
                presses.append([ZX_COMMANDS[word]])
            elif word in ZX_EXTENDED_SYMBOL:
                presses += ["E", ["ctrl", ZX_EXTENDED_SYMBOL[word]]]
            elif word in ZX_EXTENDED:
                presses += ["E", [ZX_EXTENDED[word]]]
            elif word in ZX_SYMBOL:
                presses.append(["ctrl", ZX_SYMBOL[word]])
                quoted = word == '"'
            else:
                raise ValueError("%r: %s is a command, not at a statement's start" % (line, word))
            statement = word in (":", "THEN")
            i += len(word)
            continue
        if ch.isdigit() or ch.islower():
            presses.append([ch])
            statement = statement and ch.isdigit() and line[:i + 1].strip().isdigit()
        else:
            raise ValueError("%r: no key for %r" % (line, ch))
        i += 1
    presses.append(["ret"])
    return presses


def zx_type(s, program):
    keys = s.keys()
    for line in program.strip("\n").split("\n"):
        last = None
        for press in zx_keys(line):
            if press == last:
                time.sleep(0.15)  # the ROM takes a key held again as one held on
            if press == "E":
                keys.press("shift", "ctrl")
            else:
                keys.press(*press)
            last = press
        time.sleep(0.3)


# An emulator's screen sits in the middle of the display, scaled by the
# largest whole number that fits. Its pictures are its own pixels, twice.
ZX_SIZE = (320, 240)
C64_SIZE = (392, 272)


def machine_pixels(shot, size):
    """The emulator's screen in SHOT at its own size: (w, h, rgb)."""
    width, height, rgb = shot
    w, h = size
    scale = min(width // w, height // h)
    x0, y0 = (width - w * scale) // 2, (height - h * scale) // 2
    out = bytearray(w * h * 3)
    for y in range(h):
        start = ((y0 + y * scale) * width + x0) * 3
        row = rgb[start:start + w * scale * 3]
        for c in range(3):
            out[y * w * 3 + c:(y + 1) * w * 3:3] = row[c::scale * 3]
    return w, h, bytes(out)


def indexed(frame):
    """A frame as (palette, indexes), at most 256 colours."""
    w, h, rgb = frame
    colours = {}
    indexes = bytearray(w * h)
    for i in range(w * h):
        c = rgb[3 * i:3 * i + 3]
        indexes[i] = colours.setdefault(c, len(colours))
    if len(colours) > 256:
        raise smoke.Failure("more than 256 colours")
    return colours, indexes


def doubled(w, h, indexes):
    out = bytearray()
    for y in range(h):
        row = bytearray(2 * w)
        line = indexes[y * w:(y + 1) * w]
        row[0::2] = line
        row[1::2] = line
        out += row + row
    return bytes(out)


def png_chunk(kind, body):
    return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body) & 0xFFFFFFFF)


def write_machine_png(path, frames, delays=None):
    """FRAMES (from machine_pixels) as an indexed PNG at twice their size.
    More than one makes an animated PNG, each frame shown for its DELAYS
    (seconds) and stored as the band of rows that changed; a frame that
    changes nothing lengthens the one before."""
    w, h, _ = frames[0]
    palette = {}
    pictures = []
    for frame in frames:
        colours, local = indexed(frame)
        remap = bytes(palette.setdefault(c, len(palette)) % 256 for c in colours)
        pictures.append(doubled(w, h, local.translate(remap.ljust(256, b"\0"))))
    if len(palette) > 256:
        raise smoke.Failure("more than 256 colours")
    W, H = 2 * w, 2 * h
    plte = b"".join(sorted(palette, key=palette.get))
    head = png_chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 3, 0, 0, 0)) + png_chunk(b"PLTE", plte)

    def data(pixels, rows):
        return zlib.compress(b"".join(b"\0" + pixels[y * W:(y + 1) * W] for y in rows), 9)

    if len(pictures) == 1:
        body = png_chunk(b"IDAT", data(pictures[0], range(H)))
    else:
        delays = list(delays or [0.1] * len(pictures))
        kept = [[pictures[0], delays[0], 0, H]]  # picture, delay, first row, end row
        for picture, delay in zip(pictures[1:], delays[1:]):
            before = kept[-1][0]
            rows = [y for y in range(H) if picture[y * W:(y + 1) * W] != before[y * W:(y + 1) * W]]
            if rows:
                kept.append([picture, delay, rows[0], rows[-1] + 1])
            else:
                kept[-1][1] += delay
        body = png_chunk(b"acTL", struct.pack(">II", len(kept), 0))
        sequence = 0
        for n, (picture, delay, top, bottom) in enumerate(kept):
            ms = max(1, round(delay * 1000))
            body += png_chunk(b"fcTL", struct.pack(">IIIIIHHBB", sequence, W, bottom - top, 0, top,
                                                   ms, 1000, 0, 0))
            sequence += 1
            compressed = data(picture, range(top, bottom))
            if n == 0:
                body += png_chunk(b"IDAT", compressed)
            else:
                body += png_chunk(b"fdAT", struct.pack(">I", sequence) + compressed)
                sequence += 1
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + head + body + png_chunk(b"IEND", b""))
    print("ok   - %s" % os.path.basename(path), flush=True)


def machine_shot(s, name, size):
    write_machine_png(os.path.join(s.out, name + ".png"), [machine_pixels(s.grab(), size)])


def machine_movie(s, name, size, seconds, fps=10, during=None):
    """SECONDS of the emulator's screen as an animated PNG; DURING, if
    given, is called with the frame number before each frame (to press
    keys)."""
    frames, delays = [], []
    step = 1.0 / fps
    start = time.monotonic()
    n = 0
    while time.monotonic() - start < seconds:
        if during:
            during(n)
        t = time.monotonic()
        frames.append(machine_pixels(s.grab(), size))
        n += 1
        spent = time.monotonic() - t
        if spent < step:
            time.sleep(step - spent)
        delays.append(max(step, spent))
    write_machine_png(os.path.join(s.out, name + ".png"), frames, delays)


def media(*pairs):
    """A scene needs files of your own: (path under --media, path on the volume)."""
    def mark(scene):
        scene.media = pairs
        return scene
    return mark


def launch(s, command, machine):
    s.type(command, wait=("in front \\(%s\\)" % machine).encode())


ZX_PROGRAM = """
10 BORDER 1: PAPER 1: INK 6: CLS
20 FOR x=0 TO 255 STEP 5
30 PLOT x,0: DRAW 255-2*x,175
40 NEXT x
50 PRINT AT 10,9; PAPER 2; INK 7;" ZX Spectrum "
"""


def zx_boot(s):
    """The ZX Spectrum: 48K BASIC, and OpenSE BASIC."""
    launch(s, "!gozx", "ZX Spectrum")
    time.sleep(3)
    machine_shot(s, "zx-boot", ZX_SIZE)
    s.keys().press("esc")
    time.sleep(2)
    launch(s, "!gozx --rom opense", "ZX Spectrum")
    time.sleep(3)
    machine_shot(s, "zx-opense", ZX_SIZE)


def zx_program(s):
    """A program typed into the Spectrum with its keyword keys, then run."""
    launch(s, "!gozx", "ZX Spectrum")
    time.sleep(3)
    zx_type(s, ZX_PROGRAM)
    time.sleep(1)
    machine_shot(s, "zx-program", ZX_SIZE)
    s.keys().press("r")  # RUN, at the K cursor
    s.keys().press("ret")
    machine_movie(s, "zx-run", ZX_SIZE, 7, fps=8)


@media(("zx/games/manic_miner.z80", "emulators/zx/images/manic_miner.z80"),
       ("zx/games/jetpac.z80", "emulators/zx/images/jetpac.z80"))
def zx_games(s):
    """Manic Miner's title and Jetpac's start, from snapshots of your own."""
    launch(s, "!gozx manic_miner.z80", "ZX Spectrum")
    time.sleep(2)
    machine_movie(s, "zx-manic-miner", ZX_SIZE, 10, fps=6)
    s.keys().press("esc")
    time.sleep(2)
    launch(s, "!gozx jetpac.z80", "ZX Spectrum")
    time.sleep(3)
    machine_shot(s, "zx-jetpac-menu", ZX_SIZE)
    s.keys().press("5", hold=0.2)  # START GAME
    time.sleep(1)
    machine_movie(s, "zx-jetpac", ZX_SIZE, 8, fps=8)


# The open ROMs' BASIC is young: FOR, IF and the functions (RND, CHR$...)
# say NOT IMPLEMENTED yet (and PRINT's ; prints itself), so their program
# prints, POKEs and loops with GOTO; the maze needs Commodore's BASIC.
C64_PROGRAM = """10 poke 53281,0
20 poke 646,2: print "koraos"
30 poke 646,7: print "on the"
40 poke 646,13: print "open roms"
50 goto 20
"""
C64_MAZE = """10 print chr$(147);
20 poke 646,rnd(1)*15+1
30 print chr$(205.5+rnd(1));
40 goto 20
"""


def c64_boot(s):
    """The Commodore 64 on its open ROMs."""
    launch(s, "!go64", "Commodore 64")
    time.sleep(3)
    machine_shot(s, "c64-boot", C64_SIZE)


def c64_program(s):
    """A program typed into the C64 on its open ROMs: the listing, then its run."""
    launch(s, "!go64", "Commodore 64")
    time.sleep(3)
    s.keys().type(C64_PROGRAM + "list\n")
    time.sleep(1)
    machine_shot(s, "c64-program", C64_SIZE)
    s.keys().type("run\n")
    machine_movie(s, "c64-run", C64_SIZE, 3, fps=6)
    s.keys().press("tab", hold=0.3)  # RUN/STOP
    time.sleep(1)
    machine_shot(s, "c64-stopped", C64_SIZE)


C64_ROMS = [("c64/C64 BASIC ROM/%s" % name, "emulators/c64/roms/commodore/%s" % name)
            for name in ("basic.rom", "kernal.rom", "chargen.rom")]


@media(*C64_ROMS)
def c64_rom(s):
    """The C64 on Commodore's ROMs (licensed, your own), and the 10 PRINT maze."""
    launch(s, "!go64 --rom emulators:c64/roms/commodore", "Commodore 64")
    time.sleep(5)
    machine_shot(s, "c64-commodore", C64_SIZE)
    s.keys().type(C64_MAZE + "run\n")
    machine_movie(s, "c64-maze", C64_SIZE, 16, fps=4)


def c64_colours(shot):
    return len(set(shot[2][i:i + 3] for i in range(0, len(shot[2]), 3 * 7)))


def bubble_bobble_playing(shot):
    """Round 1's red brick wall down the left of the playfield."""
    w, h, rgb = shot
    red = bytes.fromhex("813338")
    return sum(rgb[(y * w + x) * 3:(y * w + x) * 3 + 3] == red
               for y in range(40, 240) for x in range(40, 56)) > 500


@media(*C64_ROMS, ("c64/games/bubble_bobble.d64", "emulators/c64/images/bubble_bobble.d64"))
def c64_game(s):
    """Bubble Bobble from a D64 of your own: its title, then a game."""
    launch(s, "!go64 --rom emulators:c64/roms/commodore bubble_bobble.d64", "Commodore 64")
    keys = s.keys()
    # The program loads once BASIC is ready, then the crack's intro and menu
    # (fire goes on), then the game's titles, in turn.
    deadline = time.monotonic() + 90
    titled = False
    while not titled:
        if time.monotonic() > deadline:
            raise smoke.Failure("no Bubble Bobble title")
        time.sleep(2)
        shot = machine_pixels(s.grab(), C64_SIZE)
        if c64_colours(shot) >= 9:  # the title, drawing itself in
            titled = True
            time.sleep(4)
            machine_shot(s, "c64-bubble-title", C64_SIZE)
        elif time.monotonic() > deadline - 70:
            keys.press("kp_0", hold=0.3)
    # Fire, then 1 (held: the game looks at the keys now and then) for one player.
    while not bubble_bobble_playing(machine_pixels(s.grab(), C64_SIZE)):
        if time.monotonic() > deadline:
            raise smoke.Failure("no game of Bubble Bobble")
        keys.press("kp_0", hold=0.3)
        time.sleep(2)
        keys.press("1", hold=1.5)
        time.sleep(2)
    time.sleep(2)
    moves = {2: "kp_6", 8: "kp_0", 12: "kp_4", 20: "kp_8", 26: "kp_6", 32: "kp_0", 36: "kp_4", 44: "kp_0"}

    def play(n):
        if n in moves:
            keys.press(moves[n], hold=0.25, gap=0)
    machine_movie(s, "c64-bubble-play", C64_SIZE, 7, fps=8, during=play)


def colour_count(shot, rgb):
    """How many pixels of SHOT have the colour RGB (hex)."""
    wanted = bytes.fromhex(rgb)
    pixels = shot[2]
    return sum(pixels[i:i + 3] == wanted for i in range(0, len(pixels), 3))


@media(("c64/games/galaxian.crt", "emulators/c64/images/galaxian.crt"),
       ("c64/games/wonder_boy.crt", "emulators/c64/images/wonder_boy.crt"))
def c64_cartridges(s):
    """Cartridges of your own, on the open ROMs: a game of Galaxian, then
    one of Wonder Boy (an Ocean cartridge, bank-switched)."""
    launch(s, "!go64 galaxian.crt", "Commodore 64")
    keys = s.keys()
    deadline = time.monotonic() + 90

    def playing(shot):
        """The aliens (blue), without the title's red copyright lines."""
        return colour_count(shot, "2e2c9b") > 500 and colour_count(shot, "813338") < 1000

    # The title waits for fire.
    while not playing(machine_pixels(s.grab(), C64_SIZE)):
        if time.monotonic() > deadline:
            raise smoke.Failure("no game of Galaxian")
        time.sleep(2)
        keys.press("kp_0", hold=0.3)
    time.sleep(1)
    shots = {4: "kp_4", 10: "kp_0", 16: "kp_6", 24: "kp_0", 32: "kp_6", 38: "kp_0"}

    def shoot(n):
        if n in shots:
            keys.press(shots[n], hold=0.4 if shots[n] != "kp_0" else 0.15, gap=0)
    machine_movie(s, "c64-galaxian", C64_SIZE, 6, fps=8, during=shoot)
    keys.press("esc")
    time.sleep(2)
    launch(s, "!go64 wonder_boy.crt", "Commodore 64")
    keys = s.keys()
    deadline = time.monotonic() + 120
    # The title waits for F1 (one player); the forest is green.
    while colour_count(machine_pixels(s.grab(), C64_SIZE), "56ac4d") < 8000:
        if time.monotonic() > deadline:
            raise smoke.Failure("no game of Wonder Boy")
        time.sleep(3)
        keys.press("f1", hold=0.3)
    time.sleep(2)
    moves = {4: "kp_6", 30: "kp_0", 34: "kp_6"}

    def play(n):
        if n in moves:
            keys.press(moves[n], hold=1.5 if moves[n] == "kp_6" else 0.3, gap=0)
    machine_movie(s, "c64-wonder-boy", C64_SIZE, 6, fps=8, during=play)


SCENES = {f.__name__.replace("_", "-"): f for f in
          (koracli, help_panel, modes, os_mode, files, jobdemo, termdemo, python, classic, bbc,
           zx_boot, zx_program, zx_games, c64_boot, c64_program, c64_rom, c64_game,
           c64_cartridges)}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("scenes", nargs="*", metavar="SCENE")
    parser.add_argument("--build-dir", default=os.path.join(ROOT, "build"))
    parser.add_argument("--out", help="where the pictures go (default: BUILD_DIR/screenshots)")
    parser.add_argument("--list", action="store_true", help="name the scenes")
    parser.add_argument("--media", help="your ROMs and games, for the scenes that need them")
    args = parser.parse_args()
    if args.list:
        for name, scene in SCENES.items():
            needs = " (--media)" if getattr(scene, "media", None) else ""
            print("%-16s %s%s" % (name, (scene.__doc__ or "").strip().split("\n")[0], needs))
        return
    unknown = [name for name in args.scenes if name not in SCENES]
    if unknown:
        parser.error("no scene %s (--list names them)" % ", ".join(unknown))
    kernel = os.path.join(args.build_dir, "kernel/debug/qemu_virt/kernel.img")
    userfs = os.path.join(args.build_dir, "userfs/koraos.img")
    for path in (kernel, userfs):
        if not os.path.isfile(path):
            sys.exit("no %s: build first (./build.sh)" % path)
    out = os.path.abspath(args.out or os.path.join(args.build_dir, "screenshots"))
    os.makedirs(out, exist_ok=True)
    failed = []
    for name in args.scenes or SCENES:
        files = []
        for source, target in getattr(SCENES[name], "media", ()):
            path = os.path.join(args.media, source) if args.media else None
            if not path or not os.path.isfile(path):
                files = None
                break
            files.append((path, target))
        if files is None:
            print("skip - %s: needs files of your own (--media)" % name, flush=True)
            continue
        session = None
        try:
            session = Session(kernel, userfs, out, name, files)
            SCENES[name](session)
        except smoke.Failure as error:
            print("FAIL - %s: %s" % (name, error), flush=True)
            failed.append(name)
        finally:
            if session:
                session.close()
    if failed:
        sys.exit("failed: " + ", ".join(failed))


if __name__ == "__main__":
    main()
