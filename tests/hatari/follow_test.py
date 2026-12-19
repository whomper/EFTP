#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 AERA | Erez Yaary
"""The Transfers list follows the running row only while it is in view
(17 Dec 2026). In Hatari, connected to the test server's /pub/atari, with
more files going down than the list has rows:

  1. a run starts and the list shows the running row (it goes with it);
  2. the list moved by hand down, off the running row (Tab, then the Down key),
     stays there through seconds of progress: nothing pulls it back;
  3. moved back to show the running row, it goes with the run again: well
     down the list the running row is still on screen.

Up to 2.25 every progress update scrolled the list back to the running row.

    follow_test.py WORKDIR [MACHINE]    (Xvfb, xdotool, pip install pyftpdlib)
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
print("on %s, %s" % (m.describe(), m.prg), flush=True)
ST = m.name in ("ST", "ST-1", "STE")
for i in range(40):
    server.FILES["pub/atari/f%02d.bin" % i] = 6000
server.FILES["pub/atari/demos/Cuddly Demos.st"] = 600000 if ST else 1500000     # the first file holds the run on row 1
srv, home = server.ftp_server(work, rate=3000 if ST else 30000)
hd = server.drive_c(work, prg=m.prg)
r = rig.Rig(work, m, extra=m.network())
fails = []
SLOW = 8 if m.name in ("ST", "ST-1") else 1
PAUSE = 3 if SLOW > 1 else 1
ROW0, ROWH = 131, 16
CONNECT, DOWNLOAD = (50, 73), (240, 73)
REMOTE_X, SITE1 = 400, (60, 92)
elog = rig.machines.ci_path(hd, "eftp.log")


def check(cond, what):
    print(("ok   " if cond else "FAIL ") + what, flush=True)
    if not cond:
        fails.append(what)


def log():
    return open(elog, errors="replace").read() if os.path.exists(elog) else ""


def wait_for(cond, secs):
    t = time.time()
    while time.time() - t < secs * SLOW:
        if cond():
            return True
        time.sleep(1)
    return False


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
    r.click(REMOTE_X, ROW0 + 3 * ROWH)
    time.sleep(1.5)
    r.ctrl("a")
    time.sleep(2 * PAUSE)
    r.click(*DOWNLOAD)
    check(wait_for(lambda: "RETR" in log(), 60), "1: the run started")
    time.sleep(4 * PAUSE)

    def red(name):
        """the pixels of the running row's bar track in the list: no other row has its light grey"""
        im = Image.open(r.shot(name)).convert("RGB").crop((272, 372, 380, 470))
        # a light grey (186 on the Falcon's palette, a bluish 235 under NVDI): not white, not the text's
        return sum(1 for px in im.get_flattened_data() if min(px) >= 180 and max(px) <= 250 and max(px) - min(px) <= 20)

    def rows(name):
        return Image.open(r.shot(name)).convert("L").crop((22, 372, 270, 470))

    def names(name):
        return Image.open(r.shot(name)).convert("L").crop((22, 372, 130, 470))

    check(red("1-running") > 0, "1: the list shows the running row")

    # 2. moved down by hand (Tab to Transfers, then Down), off the running row: it stays
    r.key(K["TAB"])
    time.sleep(0.5 * PAUSE)
    for _ in range(60):          # to the end (the first row): the keys are taken slowly during a run
        r.key(K["DOWN"])
        time.sleep(0.12 * PAUSE)
    time.sleep(10 * PAUSE)
    a = rows("2-away")
    check(red("2-away-red") == 0, "2: moved off the running row, the list does not show it")
    time.sleep(8 * PAUSE)
    b = rows("2-later")
    check(not ImageChops.difference(a, b).getbbox(), "2: after 8 s of progress the list is where it was left")

    # 3. moved back to show it: it goes with the run again
    for _ in range(60):          # to the end (the first row): the keys are taken slowly during a run
        r.key(K["UP"])
        time.sleep(0.12 * PAUSE)
    time.sleep(10 * PAUSE)
    check(red("3-back") > 0, "3: moved back, the list shows the running row")
    n0 = names("3-back-names")
    wait_for(lambda: log().count("RETR") >= 40, 200)    # the run goes on to its last files
    time.sleep(6 * PAUSE)
    n1 = names("3-later")
    check(ImageChops.difference(n0, n1).getbbox() is not None, "3: later, the list has gone with the run")
finally:
    r.stop()
    m.stop()
    srv.close_all()

print("follow_test: %d failed" % len(fails))
sys.exit(1 if fails else 0)
