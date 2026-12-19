#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 AERA | Erez Yaary
"""Where EFTP's time goes on two rows, by function (common/tests/speed/gemprof.py):
the speed rig's world (speed.py), EFTP built with its function names put in
(prgsyms.py), and Hatari's profiler from the function that starts the work
to EFTP's next event call. Never released.

    gemprof.py WORKDIR MACHINE[:SCREEN] [DISPLAY PORT]
    EFTP_PROF_PRG=old/EFTP.PRG GEMPROF_ELF=old/eftp.elf gemprof.py ...    another build

The rows: "connected, /pub listed" (from connect_site) and "a file from the
folder of 400: its start" (from shortcut, the key's first function).
"""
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
server.FILES["pub/zbig.bin"] = 60000 if ST else 400000
srv, home = server.ftp_server(work)
font = os.environ.get("FONT")
if font and not re.fullmatch(r"\d+,\d+", font):
    sys.exit("speed.py: FONT=ID,PT, as EFTP.INF has it")
hd = server.drive_c(work, inf_extra="FONT=%s\r\n" % font if font else "", prg=m.prg)
if font:
    print("in font %s" % font, flush=True)
ELF = os.environ.get("GEMPROF_ELF") or os.path.join(ROOT, "build", "prof", "eftp.elf")
subprocess.run([sys.executable, os.path.join(HERE, "prgsyms.py"), ELF, prof, rig.machines.ci_path(hd, "eftp.prg")], check=True)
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

_Popen = subprocess.Popen


class _PipedHatari(_Popen):
    def __init__(self, *a, **k):
        if a and a[0] and "hatari" in a[0]:
            k["stdin"] = subprocess.PIPE
        _Popen.__init__(self, *a, **k)


subprocess.Popen = _PipedHatari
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


sys.path.insert(0, os.path.join(ROOT, "common", "tests", "speed"))
import gemprof  # noqa: E402


class Adapter:
    """EFTP's rig as the shared profiler wants it"""
    def __init__(self, rg):
        self.rg, self.in_act = rg, False
        self.hatari = rg.proc

    def console(self):
        return log_text()

    def release(self):
        pass

    def still(self, most=30):
        settle(2)


p = gemprof.Profiler.__new__(gemprof.Profiler)
p.work = work
p.fifo = r.fifo
p.rig = Adapter(r)
p.mhz = 8 if ST else 32 if m.name == "TT" else 16
p.syms, p.addrs, p.by_name = gemprof._symbols(ELF)
p.break_at, p.after_event, p.top, p.base = "evnt_multi_", None, int(os.environ.get("TOP", "12")), None


def debug(cmd):
    r.cmd("hatari-debug", *cmd.split())


p.debug = lambda cmd: debug(cmd)
try:
    if not wait_for(lambda: "AESSTART" in log_text(), 120):
        sys.exit("EFTP never started")
    settle(2)
    p.begin()
    p.after_event = "connect_site"

    def connect():
        r.click(*CONNECT)
        time.sleep(1.5 * SLOW)
        r.click(*SITE1)
        must(lambda: elog_has("CWD /pub"), 60 * SLOW, "the connection to /pub")
    print(p.action("connected, /pub listed", connect, settle=10 * SLOW), flush=True)
    r.click(REMOTE_X, ROW0)
    time.sleep(1 * SLOW)
    r.type("m")
    time.sleep(1 * SLOW)
    r.key(K["RETURN"])
    must(lambda: elog_has("CWD /pub/many") or elog_has("CWD many"), 30 * SLOW, "the folder of 400")
    settle(4, 180)
    ftpd_log = os.path.join(work, "ftpd.log")
    r.key(K["DOWN"])
    r.key(K["DOWN"])
    time.sleep(1 * SLOW)
    p.after_event = "shortcut"

    def download_one():
        r.key(K["RETURN"])
        must(lambda: "RETR /pub/many/" in open(ftpd_log, errors="replace").read().replace(home, ""),
             60 * SLOW, "the file from the folder of 400")
    print(p.action("a file from the folder of 400: its start", download_one, settle=10 * SLOW), flush=True)
finally:
    r.stop()
    m.stop()
