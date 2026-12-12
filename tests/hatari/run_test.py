#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 AERA | Erez Yaary
"""While a transfer runs, the window works (decided 29 Nov 2026): the
view moves, files go to the run's end, and waiting ones come out of the
queue. In Hatari, connected to the test server's /pub/atari:

  1. zz-long.bin (1.2 MB; 640 KB on an ST) down: while it runs,
  2. the Atari's pane, clicked and Down pressed 14 times, scrolls (its
     first row isn't what it was);
  3. index.html and then the games folder, chosen on the server and sent
     with Download: two rows more in Transfers while it still runs;
  4. the games row clicked in Transfers, then Del: it says Removed;
  5. at the end: zz-long.bin whole, index.html came, games didn't
     (no GAMES folder made), no RETR of games' files;
  6. STinG 1.26.zip down, the demos folder added, Esc at once: it stops
     within seconds, nothing of demos asked for (Stop wins while files
     are added).

Between 4 and 5, the info line and the Transfers header give the same
time left (they said 21 s and 16 s, 12 Dec 2026): both read from EFTP's
memory through Hatari's debugger, with build/eftp.elf's symbols
(EFTP_ELF=, the ELF of the EFTP.PRG under test).

    run_test.py WORKDIR [MACHINE]    (Xvfb, xdotool, pip install pyftpdlib)
"""
import os
import re
import subprocess
import sys
import time

from PIL import Image, ImageChops

import rig
import server
from rig import K

work = os.path.abspath(sys.argv[1])
os.makedirs(work, exist_ok=True)
m = rig.machine(sys.argv[2] if len(sys.argv) > 2 else "Falcon-4:256", work)
print("on %s, %s" % (m.describe(), m.prg), flush=True)
if m.screen not in ("mono", "ttmed", "16", "256", "65536"):
    sys.exit("run_test.py: %s's %s screen isn't one this test knows" % (m.name, m.screen))
# the long one: a made-up file, last in /pub/atari, long enough for steps
# 2 to 4 (the Falcons take about 14 KB/s through the rig, the ST 3-4). On an
# ST the server holds the data to 3 KB/s: since common 9b0765b FAKESTNG
# takes a frame's bytes in a run, and with the serial line busy without a
# break the ST lost key presses (the IKBD's ACIA overran; 2.22's program
# too), which is the rig's, not EFTP's: a real ST's network has its pauses
ST = m.name in ("ST", "ST-1", "STE")
BIG = 640 * 1024 if ST else 1200 * 1024
server.FILES["pub/atari/zz-long.bin"] = BIG
srv, home = server.ftp_server(work, rate=3000 if ST else None)
hd = server.drive_c(work, prg=m.prg)
# an ST over the block transport (common 0a8a513): over the serial port the
# bridge's stream cost step 4 its Tab, Down and Del (4 failed on ST-1, 3 on
# the STE, 2.22's program alike), the rig's fault, not EFTP's
r = rig.Rig(work, m, extra=m.network(block=ST))


def held(scancode, shift=False, ctrl=False, alt=False):
    """a key as a finger presses it, held a moment: Hatari's keypress
    sends the press and the release back to back, and an ST busy with
    its serial line can lose the press to the release (the IKBD's ACIA
    overruns), which no one typing would see"""
    mods = [k for on, k in ((ctrl, K["CTRL"]), (shift, K["SHIFT"]), (alt, K["ALT"])) if on]
    for k in mods:
        r.cmd("hatari-event", "keydown", str(k))
    # in hex, as rig.key sends it: "1" alone would be the key 1, not Esc
    r.cmd("hatari-event", "keydown", "0x%02x" % scancode)
    time.sleep(0.04)
    r.cmd("hatari-event", "keyup", "0x%02x" % scancode)
    for k in reversed(mods):
        r.cmd("hatari-event", "keyup", str(k))
    time.sleep(0.08)


r.key = held
fails = []

SLOW = 8 if m.name in ("ST", "ST-1") else 1
PAUSE = 3 if m.name in ("ST", "ST-1") else 1
ROW0, ROWH = 131, 16
CONNECT, DOWNLOAD = (50, 73), (240, 73)
REMOTE_X, LOCAL_X, SITE1 = 400, 60, (60, 92)
QROW0 = 314 if m.screen == "mono" else 381      # the Transfers pane's first row
LOCAL_BOX = (16, 124, 290, 140)                 # the Atari pane's first row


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


def row(n):
    return ROW0 + n * ROWH


def press(x, y):
    """a click while EFTP runs a transfer: from the screen's corner (Hatari
    moves the mouse by steps, and a long way drifts) and held 0.3 s (EFTP
    looks at the mouse between pieces of the transfer)"""
    r.move(0, 0)
    time.sleep(0.5)
    r.drag(x, y, x, y, 0.3)


ELF = os.environ.get("EFTP_ELF", os.path.join(os.path.dirname(__file__), "..", "..", "build", "eftp.elf"))


def peek(*names):
    """each named variable's bytes, as Hatari's debugger dumps them
    (name, count pairs); the symbols are the ELF's, from the program's TEXT"""
    hlog = os.path.join(work, "hatari.log")
    at = os.path.getsize(hlog)
    for name, count in names:
        r.cmd("hatari-debug", "m", name, str(count))
    time.sleep(1.5)
    out = open(hlog, "rb").read()[at:].decode("latin-1")
    got = []
    for block in out.split("> m ")[1:]:
        b = bytearray()
        for line in block.splitlines():
            g = re.match(r"[0-9A-Fa-f]{8}: ((?:[0-9a-fA-F]{2} )+)", line)
            if g:
                b += bytes(int(h, 16) for h in g.group(1).split())
        got.append(bytes(b))
    return got


def time_left():
    """the time left in the info line and in the Transfers header"""
    got = peek(("main_info", 120), ("w_queue", 320))
    if len(got) < 2:
        return None, None
    info = got[0].split(b"\0")[0].decode("latin-1")
    head = [t.decode("latin-1") for t in got[1].split(b"\0") if re.search(rb"\d+/\d+ files?", t)]
    left = lambda t: (re.findall(r"\d+ (?:s|min|h \d+ min) left", t) or [""])[0]
    return left(info), left(head[0] if head else "")


def differ(a, b, box):
    x, y = Image.open(a).convert("RGB").crop(box), Image.open(b).convert("RGB").crop(box)
    d = ImageChops.difference(x, y).convert("L").point(lambda v: 255 if v else 0)
    return d.histogram()[255] / float(d.size[0] * d.size[1])


shots = os.path.join(work, "shots")
try:
    time.sleep(30)
    r.click(*CONNECT)
    time.sleep(2)
    r.click(*SITE1)
    elog = rig.machines.ci_path(hd, "eftp.log")
    flog = os.path.join(work, "ftpd.log")

    def said(s):
        return s in open(flog, errors="replace").read().replace(home, "")
    wait_for(lambda: os.path.exists(elog) and "CWD /pub" in open(elog, errors="replace").read(), 30)
    time.sleep(6)
    for _ in range(2):
        r.click(REMOTE_X, row(1), double=True)          # /pub/atari
        if wait_for(lambda: "CWD atari" in open(elog, errors="replace").read(), 6 * PAUSE):
            break
    time.sleep(3 * PAUSE)

    # 1. the long one
    sting = os.path.join(home, "pub", "atari", "zz-long.bin")
    part = os.path.join(hd, "ZZ-LONG.BIN")
    r.click(REMOTE_X, row(5))
    time.sleep(1.5)
    r.click(*DOWNLOAD)
    check(wait_for(lambda: os.path.exists(part), 60), "1: zz-long.bin under way")

    # everything from here by the keyboard, as a mouse in Hatari drifts
    # while EFTP is busy (a move to 60,163 came out at 270,113): Tab goes
    # from pane to pane (the Atari's, the server's, Transfers)

    # 2. the Atari's pane scrolls while it runs
    time.sleep(2 * PAUSE)
    before = r.shot("2-before-scroll")
    r.key(K["TAB"])                                     # the server's pane to Transfers
    time.sleep(0.5 * PAUSE)
    r.key(K["TAB"])                                     # to the Atari's
    time.sleep(1 * PAUSE)
    for _ in range(16):
        r.key(K["DOWN"])
        time.sleep(0.3 * PAUSE)
    time.sleep(3 * PAUSE)
    after = r.shot("2-scrolled")
    d = differ(before, after, LOCAL_BOX)
    check(d > 0.05, "2: the Atari's pane scrolled while it ran (its first row %.0f %% changed)" % (100 * d))
    check(os.path.getsize(part) < os.path.getsize(sting), "2: still running")

    # 3. two more to its end: index.html, then games, by their letters, ^T
    r.key(K["TAB"])                                     # to the server's pane
    time.sleep(1 * PAUSE)
    r.type("i")
    time.sleep(1 * PAUSE)
    r.ctrl("t")
    time.sleep(2 * PAUSE)
    r.type("g")
    time.sleep(3 * PAUSE)                               # an ST takes its time to get to the key
    r.ctrl("t")
    time.sleep(3 * PAUSE)
    added = r.shot("3-added")
    w, h = Image.open(added).size
    if differ(before, added, (0, QROW0 + 2 * ROWH - 6, w // 2, QROW0 + 3 * ROWH - 6)) < 0.02:
        r.ctrl("t")                                     # ^T once more: what is there already isn't added again
        time.sleep(3 * PAUSE)
        added = r.shot("3-added")
    rows2 = differ(before, added, (0, QROW0 + ROWH - 6, w // 2, QROW0 + 3 * ROWH - 6))
    check(rows2 > 0.02, "3: two rows more in Transfers while it runs (%.1f %% of them new)" % (100 * rows2))
    check(os.path.getsize(part) < os.path.getsize(sting), "3: still running")

    # 4. games out of the queue: Tab to Transfers, Down to its row, Del
    r.key(K["TAB"])
    time.sleep(1 * PAUSE)
    for _ in range(3):                                  # zz-long.bin, index.html, games
        r.key(K["DOWN"])
        time.sleep(0.5 * PAUSE)
    time.sleep(2 * PAUSE)
    chosen = r.shot("4-chosen")                         # games selected, Waiting
    r.key(K["DELETE"])
    # its state column only (the selection changed the whole row): Waiting
    # becomes Removed; an ST takes a while to get to the key
    state = (240, QROW0 + 2 * ROWH - 6, w - 40, QROW0 + 3 * ROWH - 6)
    d = 0.0
    t0 = time.time()
    while time.time() - t0 < 30 and d <= 0.01:
        time.sleep(2)
        gone = r.shot("4-removed")
        d = differ(chosen, gone, state)
    check(d > 0.01, "4: the games row says Removed (%.1f %% of its state changed)" % (100 * d))

    # 4b. the info line and the Transfers header: one time left
    syms = os.path.join(work, "eftp.nm")
    with open(syms, "w") as f:
        f.writelines(l for l in subprocess.run(["nm", "-n", ELF], capture_output=True, text=True).stdout
                     .splitlines(True) if len(l.split()) == 3)
    r.cmd("hatari-debug", "symbols", syms, "TEXT", "TEXT", "TEXT")
    time.sleep(1)
    seen = []
    for _ in range(3):
        a, b = time_left()
        if a != b:                                      # the debugger stopped it between the two
            time.sleep(0.5)
            a, b = time_left()
        seen.append((a, b))
        time.sleep(3 * PAUSE)
    check(all(a and a == b for a, b in seen),
          "4b: the info line and the Transfers header, one time left (%s)" %
          ", ".join("%s / %s" % (a or "none", b or "none") for a, b in seen))
    check(os.path.getsize(part) < os.path.getsize(sting), "4b: still running")

    # 5. the end
    check(wait_for(lambda: os.path.exists(part) and os.path.getsize(part) == os.path.getsize(sting)
                   and said("RETR /pub/atari/index.html"), 600),
          "5: zz-long.bin whole, then index.html asked for")
    time.sleep(8 * PAUSE)
    r.shot("5-end")
    got = os.path.join(hd, "INDEX~1.HTM")
    check(os.path.exists(got), "5: index.html came")
    check(not any(n.upper().startswith("OIDS") for n in os.listdir(os.path.join(hd, "GAMES"))),
          "5: games didn't come (no OIDS.ZIP in C:\\GAMES)")
    check(not said("RETR /pub/atari/games/"), "5: none of games' files asked for")

    # 6. Stop still wins while files are added: STinG 1.26.zip down, the
    # demos folder added, Esc at once: the download stops in a few
    # seconds and nothing of demos is asked for
    sting2 = os.path.join(hd, "STING_~1.ZIP")
    r.key(K["TAB"])                                     # Transfers to the Atari's
    time.sleep(1 * PAUSE)
    r.key(K["TAB"])                                     # to the server's
    time.sleep(1 * PAUSE)
    r.type("s")                                         # STinG 1.26.zip
    time.sleep(1 * PAUSE)
    r.ctrl("t")
    check(wait_for(lambda: os.path.exists(sting2), 60), "6: STinG 1.26.zip under way")
    time.sleep(2 * PAUSE)
    r.type("d")                                         # demos, to its end
    time.sleep(1 * PAUSE)
    r.ctrl("t")
    time.sleep(0.5 * PAUSE)
    r.key(K["ESC"])
    time.sleep(5 * PAUSE)
    size = os.path.getsize(sting2) if os.path.exists(sting2) else -1
    time.sleep(5 * PAUSE)
    check(size > 0 and os.path.getsize(sting2) == size and size < 250000,
          "6: Esc stopped it while files were added (%d bytes, then no more)" % size)
    check(not said("RETR /pub/atari/demos/"), "6: nothing of demos asked for")
    r.shot("6-stopped")
finally:
    r.stop()
    m.stop()
    srv.close_all()
print("run_test: %d failed" % len(fails))
sys.exit(1 if fails else 0)
