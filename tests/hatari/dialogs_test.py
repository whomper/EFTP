#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 AERA | Erez Yaary
"""A pop-up, Settings and the About box opened and closed, one boot (the
short set of 14 Dec 2026, for common's FMD_START/FMD_FINISH pairing,
AERA-Atari 3736eb67: each saves the screen under it and gives it back):

  1. Insert in the local pane: its context menu (common's popup.c) comes;
     Esc: the window as it was;
  2. ^, : Settings (common's dialog.c) comes; Undo (its Cancel): the window as
     it was;
  3. the menu's EFTP, About EFTP...: the About box (common's aboutbox.c)
     comes; Return: the window as it was.

"As it was": the screen within 200 pixels of the one before (the clock
in the menu bar may tick). No CRASH.LOG.

    dialogs_test.py WORKDIR [MACHINE]   (Falcon-4:256 with AERA_WITH_NVDI=1, ST:mono)
"""
import os
import sys
import time

import rig
import server
from rig import K

work = os.path.abspath(sys.argv[1])
os.makedirs(work, exist_ok=True)
m = rig.machine(sys.argv[2] if len(sys.argv) > 2 else "Falcon-4:256", work)
print("on %s, %s" % (m.describe(), m.prg), flush=True)
srv, home = server.ftp_server(work)
hd = server.drive_c(work, prg=m.prg)
SLOW = 3 if m.name in ("ST", "ST-1") else 1
fails = []


def check(cond, what):
    print(("ok   " if cond else "FAIL ") + what, flush=True)
    if not cond:
        fails.append(what)


def pixels(path):
    from PIL import Image
    return Image.open(path).convert("RGB").tobytes()


def changed(a, b):
    return sum(1 for i in range(0, len(a), 3) if a[i:i + 3] != b[i:i + 3])


def opened_closed(what, open_it, close_it):
    before = pixels(r.shot(what + "-before"))
    open_it()
    r.move(630, 390)
    time.sleep(2 * SLOW)
    up = pixels(r.shot(what + "-open"))
    n = changed(up, before)
    check(n > 2000, "%s: it came (%d pixels changed)" % (what, n))
    close_it()
    r.move(630, 390)
    time.sleep(2 * SLOW)
    after = pixels(r.shot(what + "-closed"))
    n = changed(after, before)
    check(n < 200, "%s: closed, the window as it was (%d pixels changed)" % (what, n))


def about():
    r.click(40, 8)                              # the menu's EFTP
    time.sleep(1 * SLOW)
    r.click(70, 27)                             # About EFTP...


r = rig.Rig(work, m, extra=m.network())
try:
    time.sleep(30 * SLOW)
    r.click(100, 200)                           # the local pane
    r.move(630, 390)
    time.sleep(2 * SLOW)
    opened_closed("the context menu", lambda: r.key(0x52), lambda: r.key(K["ESC"]))
    opened_closed("Settings", lambda: r.key(0x33, ctrl=True), lambda: r.key(0x61))   # Undo: Cancel
    opened_closed("the About box", about, lambda: r.key(K["RETURN"]))
    r.ctrl("q")
    time.sleep(8 * SLOW)
finally:
    r.stop()
    m.stop()
    srv.close_all()
check(not os.path.exists(rig.machines.ci_path(hd, "crash.log")), "no CRASH.LOG")
print("dialogs_test:", "all passed" if not fails else "%d failed" % len(fails))
sys.exit(1 if fails else 0)
