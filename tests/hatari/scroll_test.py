#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 AERA | Erez Yaary
"""One click, one step on the window's arrows (common's gem_emu.c, linked
last since 2.22; decided 5 Dec 2026: TOS 4.04 repeated every 20 ms from the
first message, so on a fast Falcon a click moved two pages).

The server's pane scrolls with the window's own scroll bar (the AES's
WM_ARROWED; the Atari's pane and Transfers have EFTP's own bars). Its lines
moved are read from the screenshots: the server has f000.txt to f299.txt,
and the digits of a row's name (matched against the digits of the first
shot, where f000 to f009 show) give the pane's top row. Each line moved is
one WM_ARROWED EFTP acted on.

  1. a click on the down arrow moves one line;
  2. five short clicks (30 to 150 ms, half a second apart) move one line
     each, five in all;
  3. the arrow held 1.5 s moves several lines (at least 3; the count logged);
  4. a click on the track below the slider moves one page (the pane's rows
     less one);
  5. the same four while an upload runs (EFTP waits with a timer then, and
     a program with a timer lost clicks before the fix: ClaudeST).

    scroll_test.py WORKDIR [MACHINE]   (Falcon-4:16 for TOS 4.04, ST:mono for TOS 1.04)
"""
import os
import sys
import time

from PIL import Image

import rig
import server

work = os.path.abspath(sys.argv[1])
os.makedirs(work, exist_ok=True)
m = rig.machine(sys.argv[2] if len(sys.argv) > 2 else "Falcon-4:16", work)
# the window's arrows and track, and the server pane's rows, in the
# screenshots' pixels (640x480 colour, 640x400 mono)
if m.screen == "mono":
    DOWN, TRACK = (631, 368), (631, 340)       # (a round moves about 40 of the 300 rows: no way back up needed)
    ROW0, AWAY, NROWS = 127, (630, 395), 10
elif m.screen in ("16", "256", "65536", "ttmed"):
    DOWN, TRACK = (627, 444), (627, 420)
    ROW0, AWAY, NROWS = 131, (630, 470), 14
else:
    sys.exit("scroll_test.py: ST:mono, a Falcon or a TT in 640x480")
ROWH = 16
DIGX = (352, 360, 368)                          # "f000.txt": the digits' cells, 8 wide
FIRST = 3                                       # .., atari, music, then f000.txt
SLOW = m.name in ("ST", "ST-1", "STE")
for i in range(300):
    server.FILES["pub/f%03d.txt" % i] = 100 + i
server.LOCAL["BIG.BIN"] = 400 * 1024 if SLOW else 1200 * 1024
print("on %s, %s" % (m.describe(), m.prg), flush=True)
srv, home = server.ftp_server(work)
hd = server.drive_c(work, prg=m.prg)
r = rig.Rig(work, m, extra=m.network())
fails = []
counts = []


def check(cond, what):
    print(("ok   " if cond else "FAIL ") + what, flush=True)
    if not cond:
        fails.append(what)


def cell(im, x, j):
    y = ROW0 + j * ROWH - 7
    return im.crop((x, y, x + 8, y + 14)).tobytes()


DIGITS = {}


def learn(im):
    """the digits 0-9 from the pane at its top: rows f000 to f009"""
    for d in range(10):
        DIGITS[cell(im, DIGX[2], FIRST + d)] = d


def read(im):
    """(the pane's top row, its whole rows of files): from its first row whose
    name's digits all match"""
    top, rows = None, 0
    for j in range(NROWS + 2):
        ds = [DIGITS.get(cell(im, x, j)) for x in DIGX]
        if None in ds:
            continue
        rows += 1
        if top is None:
            top = ds[0] * 100 + ds[1] * 10 + ds[2] + FIRST - j
    return top, rows


def pane(name):
    r.move(*AWAY, secs=0.2)
    time.sleep(3 if SLOW else 1.5)
    return Image.open(r.shot(name)).convert("L")


def moved(a, b):
    """the lines b is scrolled down from a"""
    ta, tb = read(a)[0], read(b)[0]
    return None if ta is None or tb is None else tb - ta


def press(xy, hold, busy):
    if busy:                                    # a long way drifts while EFTP is busy
        r.move(0, 0, secs=0.2)
        time.sleep(0.3)
    r.move(*xy, secs=0.3)
    # an ST busy with a transfer takes its time over the mouse's moves: the
    # pointer reaches the arrow a second or so after Hatari was told (a press
    # at once went elsewhere, 2.21 as 2.22)
    time.sleep(1.5 if busy and SLOW else 0.3)
    r.xdo("mousedown", "1")
    time.sleep(hold)
    r.xdo("mouseup", "1")


def checks(tag, busy):
    a = pane(tag + "-0")
    if not DIGITS:
        learn(a)
        print("     the pane: top %s, %s whole rows of files" % read(a), flush=True)
    press(DOWN, 0.07, busy)
    b = pane(tag + "-1")
    n = moved(a, b)
    check(n == 1, "%s 1: one click on the down arrow moved %s line(s)" % (tag, n))
    a = b
    for hold in (0.03, 0.06, 0.09, 0.12, 0.15):
        press(DOWN, hold, busy)
        time.sleep(0.5 - hold)
    b = pane(tag + "-2")
    n = moved(a, b)
    check(n == 5, "%s 2: five short clicks (30-150 ms, 0.5 s apart) moved %s line(s)" % (tag, n))
    a = b
    press(DOWN, 1.5, busy)
    b = pane(tag + "-3")
    n = moved(a, b)
    counts.append((tag, n))
    print("     %s: WM_ARROWED in a 1.5 s hold: %s" % (tag, n), flush=True)
    check(n is not None and n >= 3, "%s 3: the arrow held 1.5 s moved %s lines (several)" % (tag, n))
    a = b
    press(TRACK, 0.07, busy)
    b = pane(tag + "-4")
    n = moved(a, b)
    # a page is the pane's rows less one (win.c's WA_DNPAGE): one page, not two
    check(n is not None and NROWS - 3 <= n <= NROWS - 1,
          "%s 4: a click on the track moved %s lines (one page, of %d rows shown)" % (tag, n, NROWS))


try:
    time.sleep(30)
    r.click(50, 73)                             # Connect
    time.sleep(2)
    r.click(60, 92)                             # the test server
    elog = rig.machines.ci_path(hd, "eftp.log")
    t = time.time()
    while time.time() - t < (120 if SLOW else 40):
        if os.path.exists(elog) and "CWD /pub" in open(elog, errors="replace").read():
            break
        time.sleep(1)
    time.sleep(20 if SLOW else 6)
    r.click(400, ROW0 + 2 * ROWH)               # a row of the server's pane
    time.sleep(1)
    checks("idle", False)
    # an upload under way: BIG.BIN, its row found from C:'s files as the pane
    # sorts them (.., the folders, then the files, without regard to case):
    # NVDI's folders and ASSIGN.SYS come before it on a machine with NVDI
    names = os.listdir(hd)
    dirs = sorted((n for n in names if os.path.isdir(os.path.join(hd, n))), key=str.lower)
    files = sorted((n for n in names if not os.path.isdir(os.path.join(hd, n))), key=str.lower)
    big = 1 + len(dirs) + [n.upper() for n in files].index("BIG.BIN")
    r.click(60, ROW0 + big * ROWH)
    part = os.path.join(home, "pub", "big.bin")     # (EFTP sends DOS names in small letters)
    for _ in range(2):                          # (an ST busy drawing the selection can miss the first)
        time.sleep(4 if SLOW else 1)
        r.click(160, 69)                        # Upload
        t = time.time()
        while time.time() - t < (40 if SLOW else 20) and not os.path.exists(part):
            time.sleep(1)
        if os.path.exists(part):
            break
    check(os.path.exists(part), "5: the upload under way")
    time.sleep(3)
    checks("running", True)
    size = os.path.getsize(part) if os.path.exists(part) else 0
    check(0 < size < server.LOCAL["BIG.BIN"], "5: still running at the end (%d bytes)" % size)
    r.key(rig.K["ESC"])                          # Stop
    time.sleep(5)
    r.ctrl("q")
    time.sleep(8)
finally:
    r.stop()
    m.stop()
    srv.close_all()
print("scroll_test: holds %s; %d failed" % (counts, len(fails)))
sys.exit(1 if fails else 0)
