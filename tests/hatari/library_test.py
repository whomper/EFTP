#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 AERA | Erez Yaary
"""Download to Library (decided 19 Dec 2026): File > Download to Library...
takes the one file marked on the server's side through the family Save
dialog with the Library as a place, and stores it there. In Hatari,
connected to the test server (pyftpdlib), with the Gateway's eftpgate
serving a Library from a folder on this computer (--library; port 2121, as
the Gateway address in EFTP.INF says; gateway/'s copy, or LIB_GATEWAY=DIR):

  1. a file marked: the command is on (File menu) and opens the dialog, with
     the Library in the drive pop-up; the line to the server is still up;
  2. a folder of the Library chosen and Save: the file is in that folder of
     the Library, as it is on the server, byte for byte, and the cache copy
     (LIB\\SAVE.TMP) is gone;
  3. Cancel stores nothing and leaves the connection;
  4. a folder marked: the command is greyed and does nothing;
  5. an Atari folder chosen in the same dialog: a plain download there.

On an ST with 1 MB (ST-1) the command is greyed instead: the overlay and
EFTP's own 256 KB don't both fit, and nothing is loaded. The memory free at
each step is read from the console, as the floor's proof.

    library_test.py WORKDIR [MACHINE]    (Xvfb, xdotool, pip install pyftpdlib)
"""
import os
import shutil
import subprocess
import sys
import time

os.environ.setdefault("EFTP_PORT", "2123")      # the Gateway has 2121

from PIL import Image, ImageChops

import rig
import server
from rig import K

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
work = os.path.abspath(sys.argv[1])
shutil.rmtree(work, ignore_errors=True)
os.makedirs(work, exist_ok=True)
m = rig.machine(sys.argv[2] if len(sys.argv) > 2 else "Falcon-4:16", work)
print("on %s, %s" % (m.describe(), m.prg), flush=True)
GW = os.environ.get("LIB_GATEWAY") or os.path.join(ROOT, "gateway")
if not os.path.exists(os.path.join(GW, "library.py")):
    print("SKIPPED: no Library in %s" % GW)
    print("library_test: 0 passed, 1 skipped")
    sys.exit(0)
ST = m.name in ("ST", "ST-1", "ST-2")
if m.name not in ("Falcon", "Falcon-4", "TT", "ST", "ST-1", "ST-2"):
    print("SKIPPED: the clicks are placed for a 640x480 or a mono 640x400 screen")
    print("library_test: 0 passed, 1 skipped")
    sys.exit(0)
server.FILES["pub/atari/Readme Doc.txt"] = 3000
srv, home = server.ftp_server(work, rate=3000 if ST else 30000)
lib = os.path.join(work, "library")
os.makedirs(os.path.join(lib, "Docs"))
os.makedirs(os.path.join(work, "gwstate"))
gw = subprocess.Popen([sys.executable, os.path.join(GW, "eftpgate.py"), "--library", lib, "--state",
                       os.path.join(work, "gwstate"), "--port", "2121", "--bind", "127.0.0.1", "-v"], cwd=GW,
                      stdout=open(os.path.join(work, "gateway.log"), "w"), stderr=subprocess.STDOUT)
hd = server.drive_c(work, inf_extra="GATE=127.0.0.1\r\n", prg=m.prg)
r = rig.Rig(work, m, extra=m.network())
fails = []
# a Falcon or TT's 640x480 screen; an ST's mono 640x400 has everything 5 to 40 pixels higher
ROW0, ROWH = (123, 16) if ST else (131, 16)
CONNECT, SITE1 = ((50, 68), (60, 88)) if ST else ((50, 73), (60, 92))
BAR = (10, 58, 150, 80) if ST else (10, 62, 150, 86)       # the toolbar's Disconnect button
FILE_MENU, ITEM = (88, 10), (114, 79 if ST else 77)       # the item's left edge: the toolbar's Disconnect ends at 110
DY = -40 if ST else 0                                      # the dialog's place
DRIVES, LIBRARY, DOCS = (190, 109 + DY), (210, 145 + DY), (210, 206 + DY)
SAVE, CANCEL = (440, 401 + DY), (343, 401 + DY)
SLOW = 8 if ST else 1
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


def done():
    print("library_test: %d failed" % len(fails), flush=True)
    return 1 if fails else 0


def differs(a, b):
    d = ImageChops.difference(Image.open(a).convert("L"), Image.open(b).convert("L"))
    return d.point(lambda v: 255 if v > 40 else 0).histogram()[255]


def nap(s):
    time.sleep(s * (4 if ST else 1))


def up(shot, ref=None):
    return not ImageChops.difference(ref or bar0, Image.open(shot).convert("L").crop(BAR)).getbbox()


def menu():
    r.click(*FILE_MENU)
    nap(1)
    r.click(*ITEM)


try:
    nap(90 if ST else 30)
    r.click(*CONNECT)
    nap(3)
    r.click(*SITE1)
    wait_for(lambda: "CWD /pub" in log(), 30)
    nap(10)
    r.click(400, ROW0 + ROWH, double=True)      # /pub/atari
    nap(5)
    r.click(400, ROW0 + 3 * ROWH)               # index.html
    nap(1.5)
    before = r.shot("0-before")
    bar0 = Image.open(before).convert("L").crop(BAR)     # the toolbar's Disconnect button

    if m.name == "ST-1":
        # a 1 MB ST has 298 KB free here: the overlay and EFTP's own 256 KB don't both fit, and the command is
        # greyed (decided 19 Dec 2026), the Library not offered, the memory untouched
        menu()
        nap(6)
        after = r.shot("1-st1")
        check(differs(before, after) < 20000, "ST-1: the command is greyed: no dialog opens")
        check("LIBRARY" not in open(os.path.join(work, "hatari.log"), errors="replace").read(),
              "ST-1: the overlay was never loaded")
        raise SystemExit(done())

    # 1. the command, the dialog and the Library in the drive pop-up
    menu()
    nap(8)
    dlg = r.shot("1-dialog")
    check(differs(before, dlg) > 5000, "1: the Save dialog opened")
    r.click(*DRIVES)
    nap(2)
    pop = r.shot("1-popup")
    check(differs(dlg, pop) > 300, "1: the drive pop-up shows more than the drives (the Library)")
    r.click(*LIBRARY)
    nap(5)
    inlib = r.shot("1-library")
    check("library" in log().lower() and "USER library" in log(), "1: the Library session opened (USER library)")
    check(up(inlib), "1: the line to the server is still up (the toolbar still says Disconnect)")

    # 2. into Docs, Save
    r.click(*DOCS, double=True)
    nap(4)
    r.shot("2-docs")
    r.click(*SAVE)
    got = os.path.join(lib, "Docs", "index.html")
    check(wait_for(lambda: os.path.exists(got), 40), "2: index.html is in the Library's Docs folder")
    nap(4)
    src = os.path.join(home, "pub", "atari", "index.html")
    if os.path.exists(got) and os.path.exists(src):
        check(open(got, "rb").read() == open(src, "rb").read(), "2: it is the server's file, byte for byte")
    tmp = rig.machines.ci_path(hd, "lib/SAVE.TMP")
    check(not os.path.exists(tmp), "2: the cache copy is gone")
    check("RETR /pub/atari/index.html" in log(), "2: it came down as a transfer (RETR)")
    bar2 = Image.open(r.shot("2-done")).convert("L").crop(BAR)    # with the status line "Stored in the Library."

    # 3. Cancel stores nothing
    files = sorted(os.listdir(os.path.join(lib, "Docs")))
    r.click(400, ROW0 + 3 * ROWH)
    nap(1)
    menu()
    nap(8)
    r.click(*CANCEL)
    nap(3)
    check(sorted(os.listdir(os.path.join(lib, "Docs"))) == files, "3: Cancel stored nothing")
    check(up(r.shot("3-after"), bar2), "3: and the line is still up")

    # 4. a folder marked: the command is greyed
    r.click(400, ROW0 + 1 * ROWH)               # demos
    nap(1.5)
    a = r.shot("4-folder")
    menu()
    nap(4)
    b = r.shot("4-after")
    check(differs(a, b) < 20000, "4: with a folder marked the command opens no dialog")
    # 5. an Atari folder in the same dialog: a plain download to it, nothing into the Library
    files = sorted(os.listdir(os.path.join(lib, "Docs")))
    r.click(400, ROW0 + 3 * ROWH)               # index.html again
    nap(1.5)
    menu()
    nap(8)
    r.shot("5-dialog")
    r.click(*SAVE)                              # the dialog starts in the Atari folder shown, C:\
    # the dialog proposes the 8+3 name for a drive; the host's name for it as the emulated disk makes it
    check(wait_for(lambda: os.path.exists(rig.machines.ci_path(hd, "index.htm")), 40), "5: an Atari folder chosen: the file comes down there")
    nap(3)
    check(sorted(os.listdir(os.path.join(lib, "Docs"))) == files, "5: and nothing goes into the Library")

    # the memory, as the program saw it at each step (on the emulator's console): the floor of EFTP's own start
    # (256 KB free after the load) held, and everything given back
    mem = {}
    for line in open(os.path.join(work, "hatari.log"), errors="replace"):
        if line.startswith("LIBRARY free "):
            w = line.split()
            mem[" ".join(w[2:-2])] = int(w[-2])
    print("  free KB: " + ", ".join("%s %d" % kv for kv in mem.items()), flush=True)
    check(mem.get("loaded", 0) >= 256, "memory: at least 256 KB free with the Library loaded")
    check(mem.get("given back") == mem.get("before") and mem.get("stored") == mem.get("before"),
          "memory: as much free after as before")
    raise SystemExit(done())
finally:
    r.stop()
    m.stop()
    srv.close_all()
    gw.terminate()


