#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 AERA | Erez Yaary
"""A key held while a transfer runs (10 Dec 2026). In Hatari, connected to
the test server's /pub/atari:

  1. everything there chosen (^A) and sent with Download: the run starts;
  2. Ctrl+T held for some seconds, so TOS repeats it: each repeat puts the
     waiting files at the run's end again;
  3. EFTP is still there: Esc stops the run (EFTP.LOG says so after the
     key was let go), its menu bar is still on the screen (the desktop's
     is another) and there is no CRASH.LOG.

Up to 2.22 each repeat was handled inside the one before (the queue's
redraw polled for events), a level deeper each time, until the 24 KB stack
ran over the AES's parameter block and TOS ended EFTP with "Illegal AES
function call" (on a Falcon the desktop then took the repeats: "Drive T:
does not exist"). The fault showed on a 1 MB ST in run_test.py; on an ST
the serial line can lose the key, so the case runs on a Falcon.

    hold_test.py WORKDIR [MACHINE] [SECONDS]    (Xvfb, xdotool, pip install pyftpdlib)
"""
import os
import sys
import time

from PIL import Image, ImageChops

import rig
import server
from rig import K

work = os.path.abspath(sys.argv[1])
os.makedirs(work, exist_ok=True)
m = rig.machine(sys.argv[2] if len(sys.argv) > 2 else "Falcon-4:16", work)
HOLD = float(sys.argv[3]) if len(sys.argv) > 3 else 10
print("on %s, %s, Ctrl+T held %g s" % (m.describe(), m.prg, HOLD), flush=True)
ST = m.name in ("ST", "ST-1", "STE")
# a run long enough to hold the key in: on an ST held to 3 KB/s, as in
# run_test.py (a serial line busy without a break loses keys)
server.FILES["pub/atari/zz-long.bin"] = 400 * 1024 if ST else 1200 * 1024
srv, home = server.ftp_server(work, rate=3000 if ST else None)
hd = server.drive_c(work, prg=m.prg)
r = rig.Rig(work, m, extra=m.network())
fails = []

SLOW = 8 if m.name in ("ST", "ST-1") else 1
PAUSE = 3 if m.name in ("ST", "ST-1") else 1
ROW0, ROWH = 131, 16
CONNECT, DOWNLOAD = (50, 73), (240, 73)
REMOTE_X, SITE1 = 400, (60, 92)


def check(cond, what):
    print(("ok   " if cond else "FAIL ") + what, flush=True)
    if not cond:
        fails.append(what)


def wait_for(cond, secs):
    t = time.time()
    while time.time() - t < secs * SLOW:
        if cond():
            return True
        time.sleep(1)
    return False


def held(scancode, secs=0.04, ctrl=False):
    """a key held down: for secs, as a finger holds it"""
    if ctrl:
        r.cmd("hatari-event", "keydown", str(K["CTRL"]))
    r.cmd("hatari-event", "keydown", "0x%02x" % scancode)
    time.sleep(secs)
    r.cmd("hatari-event", "keyup", "0x%02x" % scancode)
    if ctrl:
        r.cmd("hatari-event", "keyup", str(K["CTRL"]))
    time.sleep(0.08)


elog = rig.machines.ci_path(hd, "eftp.log")


def log():
    return open(elog, errors="replace").read() if os.path.exists(elog) else ""


try:
    time.sleep(30)
    r.click(*CONNECT)
    time.sleep(2)
    r.click(*SITE1)
    wait_for(lambda: "CWD /pub" in log(), 30)
    time.sleep(6)
    for _ in range(2):
        r.click(REMOTE_X, ROW0 + ROWH, double=True)    # /pub/atari
        if wait_for(lambda: "CWD atari" in log(), 6 * PAUSE):
            break
    time.sleep(3 * PAUSE)

    # 1. all of it down
    r.click(REMOTE_X, ROW0 + 5 * ROWH)                 # zz-long.bin: the server's pane has the keys
    time.sleep(1.5)
    r.ctrl("a")
    time.sleep(2 * PAUSE)
    r.click(*DOWNLOAD)
    check(wait_for(lambda: "RETR" in log(), 60), "1: the run started")
    time.sleep(2 * PAUSE)

    before = r.shot("1-running")

    # 2. Ctrl+T held
    held(rig.SCAN["t"], HOLD, ctrl=True)
    time.sleep(5 * PAUSE)
    r.shot("2-held")
    at = len(log())

    # 3. EFTP still there: Esc stops the run
    for _ in range(3):
        held(K["ESC"])
        if wait_for(lambda: "stopped" in log()[at:], 10 * PAUSE):
            break
    time.sleep(3 * PAUSE)
    after = r.shot("3-stopped")
    check("stopped" in log()[at:], "3: Esc after the key held stopped the run (EFTP.LOG)")
    a, b = Image.open(before).convert("RGB"), Image.open(after).convert("RGB")
    bar = (0, 0, a.size[0], 18)
    check(not ImageChops.difference(a.crop(bar), b.crop(bar)).getbbox(), "3: EFTP's menu bar still on the screen")
    check(not os.path.exists(rig.machines.ci_path(hd, "crash.log")), "3: no CRASH.LOG")
finally:
    r.stop()
    m.stop()
    srv.close_all()

print("hold_test: %d failed" % len(fails))
sys.exit(1 if fails else 0)
