#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 AERA | Erez Yaary
"""Settings' row of air and its page switches (the guidelines' Settings,
decided 2 Dec 2026; EFTP keeps its own dialog, so its own rig):

  1. every page's objects lie in the pages' area and end a full row above
     Cancel and OK: EFTP writes "SETTINGS-CROWDED page N count" to its log
     as it shows a page (NATFEATS=1, the rigs alone), and every count is 0;
  2. a switch from the fullest page, Transfers (six rows), to each other
     page leaves nothing of it, and so does one from Gateway (five): each
     page after the switch is the same, pixel for pixel, as that page
     opened fresh (Settings opened, its tab clicked);
  3. the list names the fifth page Gateway (was Secure): its tab answers
     as page 5.

    settings_air_test.py WORKDIR [MACHINE]   (ST:mono, ST:med, Falcon-4:16, TT:ttmed)
"""
import os
import re
import sys
import time

import rig
import server
from rig import K

work = os.path.abspath(sys.argv[1])
os.makedirs(work, exist_ok=True)
m = rig.machine(sys.argv[2] if len(sys.argv) > 2 else "Falcon-4:16", work)
# the tabs' places in the screenshots' (and the clicks') pixels: the list's
# names one under another, 40 pixels apart on every screen EFTP has
# (ST medium's 8-pixel font shown at twice its height)
FIRST = {"16": 161, "256": 161, "65536": 161, "ttmed": 161, "mono": 121, "med": 121}
if m.screen not in FIRST:
    sys.exit("settings_air_test.py: ST:mono, ST:med, a Falcon or a TT in 640x480")
TAB = [(140, FIRST[m.screen] + 40 * k) for k in range(5)]
FULLEST = (1, 5)                                # Transfers: six rows; Gateway: five
print("on %s, %s" % (m.describe(), m.prg), flush=True)
srv, home = server.ftp_server(work)
hd = server.drive_c(work, prg=m.prg)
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


def crowded():
    """the log's SETTINGS-CROWDED lines so far: [(page, count)]"""
    log = rig.machines.ci_path(hd, "eftp.log")   # (found whatever its case, once written)
    text = open(log, errors="replace").read() if os.path.exists(log) else ""
    return [(int(p), int(n)) for p, n in re.findall(r"SETTINGS-CROWDED page (\d+) (\d+)", text)]


def away():
    r.move(630, 395 if m.screen in ("mono", "med") else 470)
    time.sleep(1)


def settings(*pages, name="x"):
    """Settings opened, the tabs clicked in turn, a shot, Settings left by Esc"""
    r.key(0x33, ctrl=True)                      # ^,
    time.sleep(3)
    for p in pages:
        r.click(*TAB[p - 1])
        time.sleep(2)
    away()
    shot = pixels(r.shot(name))
    r.key(K["ESC"])                             # Cancel
    time.sleep(2)
    return shot


r = rig.Rig(work, m, extra=m.network())
try:
    time.sleep(30)
    away()
    fresh = {1: settings(name="fresh-1")}
    for p in range(2, 6):
        fresh[p] = settings(p, name="fresh-%d" % p)
    seen = crowded()
    check(sorted(set(p for p, _ in seen)) == [1, 2, 3, 4, 5],
          "every page shown, each its own tab (the fifth, Gateway, as page 5): %s" % sorted(set(seen)))
    check(all(n == 0 for _, n in seen), "1: no page reaches the row of air or out of its area: %s" % seen)
    for full in FULLEST:
        for p in range(1, 6):
            if p == full:
                continue
            after = settings(full, p, name="from-%d-to-%d" % (full, p))
            n = changed(after, fresh[p])
            check(n == 0, "2: page %d, then page %d: the same as page %d opened fresh (%d pixels differ)"
                  % (full, p, p, n))
    r.ctrl("q")
    time.sleep(8)
finally:
    r.stop()
    m.stop()
    srv.close_all()
print("settings_air_test: %d failed" % len(fails))
sys.exit(1 if fails else 0)
