#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 AERA | Erez Yaary
"""zone_test.py [WORK] [PRG]: Settings > Connection's time zone list under XaAES.

ARAnyM's 68040 with FreeMiNT and XaAES (common/tests/aranym/run.py). EMail 2.48
fixed a bus error under XaAES on Cancel and OK of this list, built over the
open Settings window's own tree (20 Dec 2026); EFTP's list builds in a second
tree of its own (pick_over's tree_b). The rig opens Settings > Connection's
list, scrolls to the last zone, chooses it and OK, opens it again and Cancels,
then OK in Settings and quits: the run passes only when EFTP's own "quit: out
of the AES" line is in the log (an XaAES kill shows in an alert, no log)."""
import os
import subprocess
import sys

here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(os.path.dirname(here))
work = sys.argv[1] if len(sys.argv) > 1 else "/tmp/eftp-zone"
prg = sys.argv[2] if len(sys.argv) > 2 else os.path.join(root, "binary", "eftp.prg")
indir = work.rstrip("/") + "-in"
os.makedirs(indir, exist_ok=True)
inf = os.path.join(indir, "EFTP.INF")
with open(inf, "w", newline="") as f:
    f.write("[OPTIONS]\r\nNATFEATS=1\r\nLOG=1\r\n")
settings = "click 404 8; wait 1; click 425 44; wait 3; click 233 321; wait 1"
zone = "click 440 201; wait 2"
down = " ".join(["click 560 361;"] * 40)
steps = "; ".join([
    "wait 25", settings, zone, down, "click 400 201", "shot", "click 520 425", "wait 2", "shot",
    zone, "click 425 425", "wait 2", "click 575 393", "wait 2", "ctrl q", "wait 5"])
r = subprocess.run([sys.executable, os.path.join(root, "common", "tests", "aranym", "run.py"), work, prg,
                    "--copy", inf, "--steps", steps,
                    "--expect-in", "EFTP.LOG", "quit: out of the AES"])
sys.exit(r.returncode)
