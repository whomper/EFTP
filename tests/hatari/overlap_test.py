#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 AERA | Erez Yaary
"""EFTP's window with another program's window over it, under FreeMiNT and
XaAES through common's tests/xaaes/run.py (13 Dec 2026, the family's rule:
anything drawn outside a WM_REDRAW goes through the rectangle list under
BEG_UPDATE; EUpdate's overlap_test, whomper/EUpdate 0f0dc955, is the model).

WINBOX.PRG (winbox.c) opens a window of one colour over the toolbar's
Download, the divider between the panes and the Server pane, then moves
itself 50 pixels left five times, 4 s apart: each move a redraw for EFTP of
what it uncovers. Every screenshot with the window in it: the window's work
area wholly its colour, nothing of EFTP's on it, and EFTP's rows beside it.
A press on EFTP's toolbar or divider (toolbar_click, divider_drag, drawn
through the rectangle list since 13 Dec 2026, win.c's on_view) can't be
tried here: XaAES tops the window it is pressed in.

    overlap_test.py WORK [falcon|ct60] [--nvdi]

falcon: a Falcon's 68030 on EmuTOS's own VDI; ct60: a 68040 with _CPU 60;
--nvdi with the reference NVDI under it. Needs make base in
common/tests/xaaes.
"""
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOP = os.path.normpath(os.path.join(HERE, "..", ".."))
XA = os.path.join(TOP, "common", "tests", "xaaes")
sys.path.insert(0, os.path.join(TOP, "common", "tools"))
import machines  # noqa: E402

work = os.path.abspath(sys.argv[1])
how = sys.argv[2] if len(sys.argv) > 2 and not sys.argv[2].startswith("--") else "falcon"
nvdi = "--nvdi" in sys.argv
fails = 0
FILES = ("eftp.prg", "tls.ovl", "cacert.pem", "roots.dat")
INF = "[OPTIONS]\r\nNATFEATS=1\r\nLOG=1\r\nLOCALDIR=C:\\\r\n"
# 50 s after it starts (EFTP's window is up, the whole screen), at 330,55,
# 160x260: its work area over the toolbar's Download, the divider and the
# Server pane; then 50 left five times, 4 s apart (over the local list's
# names at its last place)
WINBOX = "50 330 55 160 260 50 5 4\r\n"


def check(cond, what):
    global fails
    print(("ok   " if cond else "FAIL ") + what, flush=True)
    fails += not cond


def find(top, name):
    """a file under top, its name in any case"""
    for d, _, fs in os.walk(top):
        for f in fs:
            if f.lower() == name:
                return os.path.join(d, f)
    return None


def winbox_prg(out):
    """WINBOX.PRG from winbox.c, on the objects of common's xaaes rig (make)"""
    b = os.path.join(XA, "build")
    subprocess.run(["make", "-s", "-C", XA], check=True)
    cc = "m68k-linux-gnu-gcc"
    inc = subprocess.run([cc, "-print-file-name=include"], capture_output=True, text=True).stdout.strip()
    a = os.path.join(TOP, "common", "atari")
    obj, elf = os.path.join(work, "winbox.o"), os.path.join(work, "winbox.elf")
    subprocess.run([cc, "-m68000", "-Os", "-fomit-frame-pointer", "-ffreestanding", "-fno-builtin", "-fno-pic",
                    "-fno-pie", "-fno-tree-loop-distribute-patterns", "-fno-asynchronous-unwind-tables", "-Wall",
                    "-Werror", "-nostdinc", "-isystem", inc, "-I" + os.path.join(a, "include"), "-I" + a,
                    "-c", "-o", obj, os.path.join(HERE, "winbox.c")], check=True)
    subprocess.run([cc, "-m68000", "-nostdlib", "-static", "-no-pie", "-Wl,--emit-relocs",
                    "-Wl,-T," + os.path.join(a, "link.ld"), "-Wl,--build-id=none", "-Wl,-z,noexecstack",
                    "-Wl,--no-warn-rwx-segments", "-o", elf, os.path.join(b, "crt0.o"), obj,
                    os.path.join(b, "gem.o"), os.path.join(b, "tos.o"), os.path.join(b, "libc.o"),
                    os.path.join(b, "nf.o"), "-lgcc"], check=True)
    subprocess.run([sys.executable, os.path.join(TOP, "common", "tools", "elf2tos.py"), elf, out],
                   check=True, capture_output=True)


def box_in(path):
    """the window's work area in a screenshot (the bounding box of its
    colour, pen 3's green), and how many pixels in it are another colour;
    None when the window isn't there"""
    from PIL import Image
    im = Image.open(path).convert("RGB")
    w, h = im.size
    px = im.load()
    green = [[1 if px[x, y][1] > 200 and px[x, y][0] < 80 and px[x, y][2] < 80 else 0 for x in range(w)]
             for y in range(h)]
    # its rows and columns: those with more than 40 of its pixels (the window's
    # gadgets and size box are smaller)
    cols = [x for x in range(w) if sum(green[y][x] for y in range(h)) > 40]
    rows = [y for y in range(h) if sum(green[y]) > 40]
    if not cols or not rows:
        return None
    box = (min(cols), min(rows), max(cols) + 1, max(rows) + 1)
    if (box[2] - box[0]) * (box[3] - box[1]) < 5000:
        return None
    other = sum(1 for y in range(box[1], box[3]) for x in range(box[0], box[2]) if not green[y][x])
    return box, other


def main():
    shutil.rmtree(work, ignore_errors=True)
    os.makedirs(work)
    rel = os.path.join(work, "release")
    os.makedirs(rel)
    for f in FILES:
        shutil.copy(os.path.join(TOP, "binary", f), rel)
    with open(os.path.join(rel, "eftp.inf"), "w", newline="") as f:
        f.write(INF)
    winbox_prg(os.path.join(rel, "WINBOX.PRG"))
    with open(os.path.join(rel, "WINBOX.TXT"), "w", newline="") as f:
        f.write(WINBOX)
    args = [sys.executable, os.path.join(XA, "run.py"), os.path.join(work, "w"), machines.emutos(),
            os.path.join(rel, "eftp.prg"),
            "--copy"] + [os.path.join(rel, f) for f in FILES[1:] + ("eftp.inf", "WINBOX.PRG", "WINBOX.TXT")]
    args += ["--cnf", "run c:\\WINBOX.PRG", "--inet"]
    if nvdi:
        args += ["--nvdi"]
    if how == "ct60":
        args += ["--machine", "ct60"]
    moves = "; ".join(["wait 4; shot"] * 5)
    args += ["--wait", "30", "--steps",
             "move 5 470; until WINBOX opened; wait 3; shot; %s; until WINBOX moved, the last; wait 3; shot; "
             # EFTP topped (its title), then the divider dragged 100 pixels
             # right, a screenshot while held (the XOR line) and after
             "click 450 30; wait 3; hold 308 200 408 200 5 300; wait 3; shot"
             % moves]
    print("on", "FreeMiNT 1.17.0 + XaAES,", "the reference NVDI," if nvdi else "EmuTOS's own VDI,",
          "EmuTOS 1.4,", {"falcon": "a Falcon's 68030, VGA", "ct60": "a 68040, _CPU 60 (a CT60's stand-in)"}[how],
          "; WINBOX.PRG's window over EFTP's", flush=True)
    r = subprocess.run(args, capture_output=True, text=True, timeout=1200)
    print(r.stdout[-600:], r.stderr[-800:], flush=True)
    check(r.returncode == 0, "the rig's steps ran")
    hl = os.path.join(work, "w", "hatari.log")
    htext = open(hl, errors="replace").read() if os.path.exists(hl) else ""
    check(htext.count("WINBOX moved") == 5, "WINBOX.PRG's window opened and moved five times")
    shots = os.path.join(work, "w", "shots")
    g = sorted(os.listdir(shots)) if os.path.isdir(shots) else []
    from PIL import Image
    seen = 0
    for name in g[:7]:
        b = box_in(os.path.join(shots, name))
        if b is None:
            continue
        seen += 1
        check(b[1] == 0, "%s: the window's work area %s wholly its own (%d pixels of another colour)"
              % (name, b[0], b[1]))
        if name == g[6]:
            # EFTP's list and Server pane beside it, at their place: drawn
            # where uncovered (text, not the window's colour, right of it)
            im = Image.open(os.path.join(shots, name)).convert("RGB")
            cells = sum(1 for x in range(b[0][2] + 4, im.size[0] - 40) for y in range(140, 300)
                        if im.getpixel((x, y)) not in ((255, 255, 255), (0, 255, 0)))
            check(cells > 200, "%s: EFTP's rows drawn again beside the window (%d pixels of text)" % (name, cells))
    check(seen == 7, "the window in every screenshot after it opened (%d of 7)" % seen)
    # the divider: while held, its XOR line at x 408 down the panes (where
    # EFTP's window shows: all of it, topped); let go, the panes resized (the
    # local pane's black header band reaching past x 380; before, 213 of 700)
    check(len(g) == 9, "the divider's screenshots taken (%d of 9)" % len(g))
    if len(g) == 9:
        im = Image.open(os.path.join(shots, g[7])).convert("RGB")
        line = sum(1 for y in range(130, 340) if any(sum(im.getpixel((x, y))) < 200 for x in range(406, 411)))
        check(line > 190, "%s: the divider's line drawn while held (%d of 210 rows)" % (g[7], line))
        im = Image.open(os.path.join(shots, g[8])).convert("RGB")
        band = sum(1 for x in range(330, 380) for y in range(86, 100) if sum(im.getpixel((x, y))) < 100)
        check(band > 400, "%s: the panes resized when let go (%d of 700 pixels black, the header band)" % (g[8], band))
    out = os.path.join(work, "w", "out")
    log = find(out, "eftp.log")
    text = open(log, errors="replace").read() if log else ""
    check(find(out, "crash.log") is None, "no CRASH.LOG")
    check("Panic" not in htext and "Exception number" not in htext, "no unhandled exception or panic")
    if fails and text:
        print(text[-1200:])
    print("%d failed" % fails)
    sys.exit(fails != 0)


if __name__ == "__main__":
    main()
