#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 AERA | Erez Yaary
"""Esc during a flowing transfer (common d6df3b9f, 21 Dec 2026: conn.c's fill()
looked at conn_stop only when a read came back empty, so Esc or Undo was ignored
while a download kept the line busy). A big file comes down; Esc is pressed
while it flows; the transfer must end in a few seconds, not at the end of the file.

    esc_xfer_test.py WORKDIR MACHINE[:SCREEN] [DISPLAY PORT]
    EFTP_PROF_PRG=old/EFTP.PRG esc_xfer_test.py ...       an earlier timed build
"""#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 AERA | Erez Yaary

import json
import os
import random
import re
import shutil
import subprocess
import sys
import time

import rig
import server
from rig import K, SCAN

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))

work = os.path.abspath(sys.argv[1])
spec = sys.argv[2]
display = sys.argv[3] if len(sys.argv) > 3 else ":99"
server.PORT = int(sys.argv[4]) if len(sys.argv) > 4 else 2121
shutil.rmtree(work, ignore_errors=True)
os.makedirs(work)
m = rig.machine(spec, work)
ST = m.name in ("ST", "ST-1")
print("on %s" % m.describe(), flush=True)

# EFTP_PROF_PRG= another such build, to compare (before and after)
prof = os.environ.get("EFTP_PROF_PRG")
if not prof:
    prof = os.path.join(ROOT, "build", "prof", "EFTP.PRG")
    subprocess.run(["make", "-s", "-C", ROOT, "PROFILE=20", "build/prof/EFTP.PRG"], check=True)

rnd = random.Random(1)
WORDS = ["atari", "demo", "falcon", "music", "sndh", "game", "tool", "disk", "pic", "font", "patch",
         "readme", "source", "driver", "cpx", "acc"]
server.FILES = dict(server.FILES)
for i in range(400):
    name = "pub/many/%s-%s-%03d.%s" % (rnd.choice(WORDS), rnd.choice(WORDS), i,
                                       rnd.choice(["zip", "lzh", "txt", "st", "msa", "prg"]))
    server.FILES[name] = rnd.randrange(1, 3000)
server.FILES["pub/zbig.bin"] = 3000000 if ST else 40000000
srv, home = server.ftp_server(work)
font = os.environ.get("FONT")
if font and not re.fullmatch(r"\d+,\d+", font):
    sys.exit("speed.py: FONT=ID,PT, as EFTP.INF has it")
hd = server.drive_c(work, inf_extra="LOCALDIR=C:\\MANY\r\n" + ("FONT=%s\r\n" % font if font else ""), prg=m.prg)
if font:
    print("in font %s" % font, flush=True)
shutil.copy(prof, rig.machines.ci_path(hd, "eftp.prg"))
os.makedirs(os.path.join(hd, "MANY"))
for i in range(300):
    with open(os.path.join(hd, "MANY", "%s%03d.%s" % (rnd.choice(["FILE", "PIC", "DOC", "SND"]), i,
                                                     rnd.choice(["TXT", "PI1", "DOC", "SND"]))), "wb") as f:
        f.write(os.urandom(rnd.randrange(1, 5000)))

# where things are: the screen's rows (an ST's medium screen is shown
# with its lines doubled, so 640x400 as the mono one)
if m.screen == "mono":
    CONNECT, ROW0, SITES = (50, 68), 126, 89
elif m.screen == "med":
    CONNECT, ROW0, SITES = (50, 79), 146, 89
elif m.screen in ("16", "256", "ttmed"):
    CONNECT, ROW0, SITES = (50, 73), 131, 129
else:
    sys.exit("speed.py: %s's %s screen isn't one this rig knows" % (m.name, m.screen))
# the window's down arrow and its track above it (the server pane's scroll bar)
ARROWS = {"mono": ((631, 368), (631, 340)), "16": ((627, 444), (627, 420)),
          "256": ((627, 444), (627, 420)), "ttmed": ((627, 444), (627, 420))}.get(m.screen)
SITE1 = (CONNECT[0] + 10, CONNECT[1] + 19)
LOCAL_X, REMOTE_X = 60, 400
SLOW = 3 if ST else 1

r = rig.Rig(work, m, extra=m.network(), display=display)
hlog = os.path.join(work, "hatari.log")
elog = rig.machines.ci_path(hd, "eftp.log")
results = []          # (action, longest ms or 0, limit, tags)


def log_text():
    try:
        return open(hlog, errors="replace").read()
    except OSError:
        return ""


def settle(quiet=1.5, most=30):
    """wait until the console has been quiet for a while (a stretch is
    reported at the next event call, after it)"""
    t0 = time.time()
    n = len(log_text())
    seen = time.time()
    while time.time() - t0 < most * SLOW:
        time.sleep(0.3)
        k = len(log_text())
        if k != n:
            n, seen = k, time.time()
        elif time.time() - seen >= quiet * SLOW:
            break


held_bad = []        # presses not shown while held still (5.8, 60d1ea5)


def held_shows(name, box):
    """a press held still: its row shows selected on the screen before the
    release (TOS holds BEG_UPDATE back while the button is held; AESGAP
    can't see that wait). A selected row is its selection's fill, most of
    its pixels not white; a row not selected is most of them white"""
    from PIL import Image
    time.sleep(1.0 * SLOW)
    px = list(Image.open(r.shot(name)).convert("RGB").crop(box).getdata())
    lit = sum(1 for p in px if p != (255, 255, 255)) / float(len(px))
    ok = lit > 0.5
    print("%-44s %s" % ("  held still, before the release", "shown" if ok else "NOT SHOWN (%d%% lit)" % (100 * lit)),
          flush=True)
    if not ok:
        held_bad.append(name)


def gaps(since):
    return [(int(g.group(1)), g.group(2)) for g in re.finditer(r"AESGAP (\d+) ms (\S+)", log_text()[since:])]


def measure(action, limit, do, quiet=1.5, most=30):
    """do the action; its longest stretch from the lines that came"""
    settle(0.8)
    at = len(log_text())
    # EFTP_PROFILE=<the action's start, or several with |> EFTP_PROFILE_SYM=<nm -n of the timed
    # build's ELF>: Hatari's profiler on for that action alone, its lists in
    # hatari.log (a measurement for the hub; the times then don't count)
    prof = os.environ.get("EFTP_PROFILE") and any(action.startswith(a) for a in os.environ["EFTP_PROFILE"].split("|"))
    if prof:
        r.cmd("hatari-debug", "symbols", os.environ["EFTP_PROFILE_SYM"], "TEXT", "TEXT", "TEXT")
        r.cmd("hatari-debug", "profile", "on")
    do()
    settle(quiet, most)
    if prof:
        r.cmd("hatari-debug", "profile", "off")
        for c in ("stats", "symbols 60", "counts 40"):
            r.cmd("hatari-debug", "profile", *c.split())
            time.sleep(1)
    g = gaps(at)
    worst = max([ms for ms, _ in g] or [0])
    results.append((action, worst, limit, sorted(set(t for _, t in g))))
    print("%-44s %6s ms  (%d)%s" % (action, worst or "<20", limit, "  OVER" if worst > limit else ""), flush=True)
    return worst


def presses(action, limit, scan, n, shift=False):
    """n presses, a pause between; the longest of them"""
    def do():
        for _ in range(n):
            r.key(scan, shift=shift)
            time.sleep(0.6 * SLOW)
    return measure(action, limit, do)


def wait_for(cond, secs):
    t = time.time()
    while time.time() - t < secs:
        if cond():
            return True
        time.sleep(0.5)
    return False


def must(cond, secs, what):
    """wait_for, but a wait that runs out stops the rig: the rows after it
    would time something else (the folder of 400 was music's, 13 Nov 2026)"""
    if not wait_for(cond, secs):
        sys.exit("speed.py: %s didn't happen in %d s" % (what, secs))


def elog_has(s):
    """s in EFTP.LOG, or in the server's own log (EFTP_LOG=0 runs EFTP with
    its log off: the server's commands, its home taken out, say the same)"""
    text = ""
    for f, cut in ((elog, None), (os.path.join(work, "ftpd.log"), home)):
        try:
            t = open(f, errors="replace").read()
        except OSError:
            continue
        text += t.replace(cut, "") if cut else t
    return s in text


fails = []
try:
    if not wait_for(lambda: "AESSTART" in log_text(), 120):
        sys.exit("EFTP never started")
    settle(2)
    r.click(*CONNECT)
    time.sleep(1.5 * SLOW)
    r.click(*SITE1)
    must(lambda: elog_has("CWD /pub"), 60 * SLOW, "the connection to /pub")
    settle(3, 60)
    r.click(REMOTE_X, ROW0)
    time.sleep(1 * SLOW)
    r.type("z")                       # zbig.bin, the big file
    time.sleep(1 * SLOW)
    ftpd_log = os.path.join(work, "ftpd.log")
    r.shot("pre-return")
    r.key(K["RETURN"])                # the download begins
    # pyftpdlib logs a RETR when it ends, so the start is the local file appearing
    big = os.path.join(hd, "MANY", "ZBIG.BIN")
    must(lambda: os.path.exists(big), 60 * SLOW, "the download")
    time.sleep(6 * SLOW)              # flowing
    r.shot("esc-before")
    t0 = time.time()
    r.key(K["ESC"])

    def ended():
        # the server logs the RETR (completed=0 when cut short) as it ends
        return "RETR " in open(ftpd_log, errors="replace").read()
    got = wait_for(ended, 30 * SLOW)
    took = time.time() - t0
    r.shot("esc-after")
    print("the line after Esc (%.1f s): %s" % (took, got), flush=True)
    print(open(elog, errors="replace").read()[-600:], flush=True)
    ok = got and took < 8 * SLOW
    print(("ok   " if ok else "FAIL ") + "Esc ended the flowing transfer in %.1f s" % took, flush=True)
    if not ok:
        fails.append("esc")
finally:
    r.stop()
    m.stop()
sys.exit(1 if fails else 0)
