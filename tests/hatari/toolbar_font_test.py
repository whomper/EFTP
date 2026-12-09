#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 AERA | Erez Yaary
"""The toolbar with a small window font (9 Dec 2026): its buttons are the
AES's, their words drawn in the AES's font, so they are sized by the AES's
cell and not the window font's. With an 8x8 window font under an 8x16 AES
the buttons were 10 pixels tall and their words ran out below them.
Two boots:

  1. the default font (the system font at the AES's size): shots/default.png
  2. FONT=System,8 in EFTP.INF: shots/small.png; the panes are in 8x8
  3. the toolbar, from the window's top to the panes' black title bar, is
     the same in both: the bar as tall, the buttons and their words the same

    toolbar_font_test.py WORKDIR [MACHINE]   (Falcon-4:16 by default, ST:mono; Xvfb, xdotool, pillow)
"""
import os
import sys
import time

from PIL import Image

import rig
import server

work = os.path.abspath(sys.argv[1])
spec = sys.argv[2] if len(sys.argv) > 2 else "Falcon-4:16"
fails = []


def check(cond, what):
    print(("ok   " if cond else "FAIL ") + what, flush=True)
    if not cond:
        fails.append(what)


def boot(name, font):
    d = os.path.join(work, name)
    os.makedirs(d, exist_ok=True)
    m = rig.machine(spec, d)
    print("%s: on %s, %s, %s" % (name, m.describe(), m.prg, font or "the default font"), flush=True)
    hd = server.drive_c(d, prg=m.prg)
    if font:
        inf = rig.machines.ci_path(hd, "eftp.inf")
        with open(inf, newline="") as f:
            text = f.read()
        with open(inf, "w", newline="") as f:
            f.write(text.replace("[OPTIONS]\r\n", "[OPTIONS]\r\nFONT=%s\r\n" % font, 1))
    slow = 3 if m.name in ("ST", "ST-1", "STE") else 1
    r = rig.Rig(d, m, extra=m.network())
    try:
        time.sleep(20 * slow)
        shot = r.shot(name)
    finally:
        r.stop()
        m.stop()
    return Image.open(shot).convert("L")


def header_top(im):
    """the first row of the panes' black title bar: the first band of 6 rows
    below the menu bar with half of x 20..300 dark or more (a window's border
    is a row or two, the buttons' edges two)"""
    w, h = im.size

    def dark(y):
        return sum(1 for x in range(20, 300) if im.getpixel((x, y)) < 64) > 140
    for y in range(20, h // 2):
        if all(dark(y + k) for k in range(6)):
            return y
    return None


default = boot("default", None)
small = boot("small", "System,8")
yd, ys = header_top(default), header_top(small)
check(yd is not None and ys is not None, "2: the panes' title bar found in both (rows %s, %s)" % (yd, ys))
if yd is not None and ys is not None:
    check(yd == ys, "3: the toolbar as tall with the small font (the panes start at row %d and %d)" % (yd, ys))
    box = (0, yd - 40, 312, yd)	# the server's name, in the window font, starts past 312
    a, b = default.crop(box), small.crop(box)
    diff = sum(1 for p, q in zip(a.tobytes(), b.tobytes()) if p != q)
    check(diff == 0, "3: Connect, Upload and Download the same in both (%d pixels differ)" % diff)
print("%d failed (shots in %s/*/shots)" % (len(fails), work))
sys.exit(1 if fails else 0)
