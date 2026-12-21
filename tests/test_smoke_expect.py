# SPDX-License-Identifier: GPL-3.0-or-later
"""The smoke test's expect(): output arrives over the serial line in pieces,
and a line still arriving must not match a pattern that ends with `$`."""
import importlib.util
import io
import re
import subprocess
import sys
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location(
    "smoke", Path(__file__).resolve().parent / "run-qemu-smoke.py")
smoke = importlib.util.module_from_spec(spec)
spec.loader.exec_module(smoke)


def settled(pattern, text):
    m = smoke.settled_match(re.compile(pattern, re.MULTILINE), text)
    return m and m.group(m.lastindex or 0)


class SettledMatchTest(unittest.TestCase):
    def test_a_number_still_arriving_waits(self):
        # The flaky "koracli frames" step: 987 read as 98, 5 of 59 and so on.
        for pattern, part, whole, value in (
                (rb"^paced (\d+)\r?$", b"\r\npaced 98", b"\r\npaced 987\r\n", b"987"),
                (rb"^PACED (\d+) *\r?$", b"\r\nPACED 5", b"\r\nPACED 59 \r\n", b"59"),
                (rb"PACED *(\d+)\r?$", b"\x1b[0mPACED 2", b"\x1b[0mPACED 200\r\n", b"200"),
                (rb"\] exited with (-?\d+)", b"[12] exited with 1", b"[12] exited with 13\r\n",
                 b"13")):
            self.assertIsNone(settled(pattern, part), pattern)
            self.assertEqual(settled(pattern, whole), value, pattern)

    def test_a_line_still_arriving_waits(self):
        self.assertIsNone(settled(rb"^jobprobe: (ok|FAILED.*)\r?$", b"jobprobe: FAILED at"))
        self.assertEqual(settled(rb"^jobprobe: (ok|FAILED.*)\r?$", b"jobprobe: FAILED at 3\r\n"),
                         b"FAILED at 3\r")  # .* takes the \r
        self.assertIsNone(settled(rb"^READY\.\r?$", b"READY."))
        self.assertEqual(settled(rb"^READY\.\r?$", b"READY.\r\n"), b"READY.\r")

    def test_a_prompt_matches_at_the_end(self):
        self.assertEqual(settled(rb"\x1b\[J\$ ", b"\r\x1b[J$ "), b"\x1b[J$ ")
        self.assertEqual(settled(rb"^>>> ", b"MicroPython\r\r\n>>> "), b">>> ")
        self.assertEqual(settled(rb"\] exited with 0", b"[7] exited with 0"),
                         b"] exited with 0")

    def test_a_match_before_the_end_is_taken(self):
        self.assertEqual(settled(rb"^paced (\d+)\r?$", b"paced 990\r\n>>> "), b"990")
        self.assertIsNone(settled(rb"^paced (\d+)\r?$", b">>> "))


class ExpectTest(unittest.TestCase):
    """expect() on output that a process writes in pieces, as QEMU's serial
    line does: a number split between two reads."""

    def expect_from(self, pieces, pattern):
        script = ("import os, sys, time\n"
                  "for piece in sys.argv[1:]:\n"
                  "    os.write(1, piece.encode())\n"
                  "    time.sleep(0.3)\n")
        q = smoke.Qemu.__new__(smoke.Qemu)
        q.pending = b""
        q.log = io.BytesIO()
        q.proc = subprocess.Popen([sys.executable, "-c", script, *pieces],
                                  stdout=subprocess.PIPE)
        self.addCleanup(q.proc.wait)
        self.addCleanup(q.proc.stdout.close)
        return q.expect(pattern, timeout=10)

    def test_a_split_number_is_read_whole(self):
        m = self.expect_from(["\r\npaced 98", "7\r\n>>> "], rb"^paced (\d+)\r?$")
        self.assertEqual(m.group(1), b"987")

    def test_a_split_line_is_read_whole(self):
        m = self.expect_from(["PACED 5", "9 \r\nREADY.\r\n"], rb"^PACED (\d+) *\r?$")
        self.assertEqual(m.group(1), b"59")


if __name__ == "__main__":
    unittest.main()
