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
"""

import argparse
import importlib.util
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG = 'config.font = "spleen-12x24"\n'

spec = importlib.util.spec_from_file_location("smoke", os.path.join(ROOT, "tests/run-qemu-smoke.py"))
smoke = importlib.util.module_from_spec(spec)
spec.loader.exec_module(smoke)


class Session:
    """A KoraCLI to type into, on a QEMU of its own."""

    def __init__(self, kernel, userfs, out, name):
        self.out = out
        self.name = name
        self.work = tempfile.mkdtemp(prefix="shot-", dir=out)
        disk = os.path.join(self.work, "disk.img")
        shutil.copyfile(userfs, disk)
        config = os.path.join(self.work, "config.py")
        with open(config, "w") as f:
            f.write(CONFIG)
        subprocess.run(["mcopy", "-o", "-i", disk, config, "::/s/config.py"], check=True)
        extra = ["-device", "ramfb", "-device", "virtio-keyboard-device",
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

    def shot(self, name=None):
        name = name or self.name
        self.q.screendump(name)
        shutil.move(os.path.join(self.work, name + ".png"), os.path.join(self.out, name + ".png"))
        print("ok   - %s.png" % name, flush=True)

    def close(self):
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


SCENES = {f.__name__.replace("_", "-"): f for f in
          (koracli, help_panel, modes, os_mode, files, jobdemo, termdemo, python, classic, bbc)}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("scenes", nargs="*", metavar="SCENE")
    parser.add_argument("--build-dir", default=os.path.join(ROOT, "build"))
    parser.add_argument("--out", help="where the pictures go (default: BUILD_DIR/screenshots)")
    parser.add_argument("--list", action="store_true", help="name the scenes")
    args = parser.parse_args()
    if args.list:
        for name, scene in SCENES.items():
            print("%-16s %s" % (name, (scene.__doc__ or "").strip().split("\n")[0]))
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
        session = None
        try:
            session = Session(kernel, userfs, out, name)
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
