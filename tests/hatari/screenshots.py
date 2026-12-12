#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 AERA | Erez Yaary
"""The pictures in docs/: EFTP.PRG on a Falcon in 640x480 with 256
colours (a folder coming down, one going up, one file on its way), the
Site Manager on an SFTP site, Settings > Gateway, and the same program on
a 1 MB ST with a monochrome monitor.

    screenshots.py WORKDIR     (Xvfb, xdotool, pip install pyftpdlib)
    screenshots.py WORKDIR showcase

showcase makes the README's picture, docs/screenshot.png, as the family's
rule for showcase pictures has it (guidelines 1.5, 10 Dec 2026): the
reference configuration (Falcon-4:256, TOS 4.04, NVDI), 640 x 480, a
palette PNG, both panes mid-transfer with the bar, no pointer. Its files
are made for the picture: made-up names, random bytes (docs/DEVELOPING.md,
Pictures).

The machines are Falcon:256 and ST-1:mono (common/tools/machines.py), on
the real TOS when it is in ~/.aera/tos; AERA_TOS=emutos for EmuTOS's.
"""
import os
import shutil
import sys
import time

import rig
import server
from rig import K

HERE = os.path.dirname(os.path.abspath(__file__))
DOCS = os.path.normpath(os.path.join(HERE, "..", "..", "docs"))
work = os.path.abspath(sys.argv[1])
ROW0, ROWH = 131, 16


def row(n):
    return ROW0 + n * ROWH


def keep(r, shot, name):
    shutil.copy(r.shot(shot), os.path.join(DOCS, name))


# a Direct connection on, a Gateway, and an SFTP site besides the test server's
SECURE = "FALCON=1\r\nGATE=192.168.1.20\r\nGATEPORT=2121\r\n"
SFTP_SITE = ("[SITE]\r\nNAME=My web space\r\nHOST=sftp.example.org\r\nPROTOCOL=sftp\r\n"
             "ANONYMOUS=0\r\nUSER=webuser\r\nREMOTEDIR=/var/www\r\nLOCALDIR=C:\\WEB\r\n")


def session(spec):
    os.makedirs(work, exist_ok=True)
    m = rig.machine(spec, work)
    print("on %s, %s" % (m.describe(), m.prg), flush=True)
    srv, home = server.ftp_server(work)
    hd = server.drive_c(work, inf_extra=SECURE if m.prg == "eftp.prg" else "", prg=m.prg)
    if m.prg == "eftp.prg":
        with open(rig.machines.ci_path(hd, "eftp.inf"), "a", newline="") as f:
            f.write(SFTP_SITE)
    r = rig.Rig(work, m, extra=m.network())      # FAKESTNG and its bridge
    return r, srv, m


# the showcase picture's files, made for it (made-up names, random bytes)
SHOW_SERVER = {
    "pub/atari/demos/aurora.zip": 380000, "pub/atari/demos/plasma-tunnel.zip": 210000,
    "pub/atari/games/asteroid-belt.zip": 150000, "pub/atari/music/chiptunes-vol1.zip": 600000,
    "pub/atari/pictures/harbour-at-dusk.png": 46000, "pub/atari/pictures/pixel-garden.gif": 31000,
    "pub/atari/pictures/red-kite.png": 52000, "pub/atari/pictures/snowy-peaks.png": 61000,
    "pub/atari/chiptunes-2.zip": 6300000, "pub/atari/paint-1.4.zip": 310000,
    "pub/atari/index.html": 2400, "pub/atari/readme.txt": 1800,
    "pub/atari/starfield.prg": 64000, "pub/atari/sunset.png": 220000,
}
SHOW_LOCAL = {"TUNES/MOONLIT.SND": 42000, "TUNES/GALLOP.SND": 38000, "TUNES/HARBOUR.SND": 51000,
              "TUNES/NIGHTRUN.SND": 47000, "GAMES/ASTEROID.PRG": 90000, "DEMOS/PLASMA.PRG": 70000,
              "NOTES.TXT": 3000, "LETTER.TXT": 2100}


# the lines a running transfer redraws: the info line, Transfers' header
# and its running row; the picture takes them from the first shot as they are
MOVING = ((0, 42, 640, 64), (0, 350, 640, 370), (0, 446, 640, 474))


def unpointed(r, name):
    """the screen without the pointer: three shots, the pointer each time
    somewhere else in the panes (never on the menu bar: TOS opens a menu
    under it; the mouse moves by steps, so where it lands isn't exact), and
    each pixel as two of them have it, the lines in MOVING from the first.
    The pointer must not be in MOVING in the first shot: the run fails then"""
    from PIL import Image, ImageChops
    shots = []
    for i, dx in enumerate((0, 120, -240)):           # by steps from where it is (relative, as
        for _ in range(abs(dx) // 10):                # Hatari moves the Atari's mouse)
            r.xdo("mousemove_relative", "--", str(10 if dx > 0 else -10), "0")
            time.sleep(0.03)
        time.sleep(1)
        shots.append(Image.open(r.shot("%s-%d" % (name, i))).convert("RGB"))
    a, b, c = shots
    agree = ImageChops.difference(b, c).convert("L").point(lambda v: 255 if v == 0 else 0)
    out = Image.composite(b, a, agree)              # where b and c agree, theirs; else a's
    for box in MOVING:
        if ImageChops.difference(a.crop(box), b.crop(box)).getbbox() and \
           ImageChops.difference(b.crop(box), c.crop(box)).getbbox() is None:
            raise RuntimeError("the pointer was in a line that changes, %s" % (box,))
        out.paste(a.crop(box), box[:2])
    return out


def showcase():
    from PIL import Image
    os.environ["AERA_WITH_NVDI"] = "1"
    os.makedirs(work, exist_ok=True)
    m = rig.machine("Falcon-4:256", work)
    print("showcase on %s, %s" % (m.describe(), m.prg), flush=True)
    # the server at 180 KB/s, a real Falcon's network card's rate, and FAKESTNG
    # over the block transport (common 0a8a513): over the serial port Hatari's
    # Falcon takes about 65 KB/s in and sends 7, and the rows would say so
    srv, home = server.ftp_server(work, rate=int(os.environ.get("SHOW_RATE", "180000")) or None)
    shutil.rmtree(os.path.join(home, "pub", "atari"))
    for p, size in SHOW_SERVER.items():
        os.makedirs(os.path.dirname(os.path.join(home, p)), exist_ok=True)
        with open(os.path.join(home, p), "wb") as f:
            f.write(os.urandom(size))
    hd = server.drive_c(work, prg=m.prg)
    shutil.rmtree(os.path.join(hd, "GAMES"), ignore_errors=True)
    for name in ("README.TXT", "NOTES.TXT"):
        if os.path.exists(os.path.join(hd, name)):
            os.remove(os.path.join(hd, name))
    for p, size in SHOW_LOCAL.items():
        os.makedirs(os.path.dirname(os.path.join(hd, p)) or hd, exist_ok=True)
        with open(os.path.join(hd, p), "wb") as f:
            f.write(os.urandom(size))
    r = rig.Rig(work, m, extra=m.network(block=True))
    try:
        time.sleep(30)
        r.ctrl("k")
        time.sleep(2)
        r.key(K["RETURN"])                     # the test server
        time.sleep(15)
        r.click(400, row(1), double=True)      # /pub/atari
        time.sleep(6)
        r.click(400, row(4))                   # pictures, down
        time.sleep(1.5)
        r.click(240, 73)
        time.sleep(25)
        # (folders first, names without regard to case: C:\\ has .., AUTO,
        # BTFONTS, DEMOS, GAMES, GEMSYS, PICTURES (just down), TUNES;
        # BTFONTS and GEMSYS are NVDI's)
        r.click(60, row(7))                    # TUNES, up
        time.sleep(1.5)
        r.drag(60, row(7), 450, 300)
        time.sleep(30)
        # /pub/atari: .., demos, games, music, pictures, TUNES (just up),
        # chiptunes-2.zip, index.html, paint-1.4.zip, readme.txt,
        # starfield.prg, sunset.png
        r.click(400, row(6))                   # chiptunes-2.zip, on its way
        time.sleep(1.5)
        r.click(240, 73)
        time.sleep(2)
        r.move(400, 230)                       # the pointer into the server's pane, clear of the menus
        time.sleep(int(os.environ.get("SHOW_WAIT", "15")))
        pic = unpointed(r, "showcase")
        pic.convert("P", palette=Image.ADAPTIVE, colors=256).save(os.path.join(DOCS, "screenshot.png"),
                                                                    optimize=True)
        print("docs/screenshot.png", flush=True)
    finally:
        r.stop()
        m.stop()
        srv.close_all()


if sys.argv[2:] == ["showcase"]:
    showcase()
    sys.exit(0)

# the Falcon, in colour
r, srv, m = session("Falcon:256")
try:
    time.sleep(30)
    r.ctrl("k")
    time.sleep(2)
    r.click(130, 161)                          # My web space: SFTP, through the Gateway
    r.move(600, 450)                           # the pointer out of the picture's way
    time.sleep(1.5)
    keep(r, "sites", "sites.png")
    r.click(130, 129)                          # the test server again, and Connect
    time.sleep(1.5)
    r.key(K["RETURN"])
    time.sleep(15)
    r.click(400, row(1), double=True)          # /pub/atari
    time.sleep(6)
    r.click(400, row(1))                       # demos, down
    time.sleep(1.5)
    r.click(240, 73)
    time.sleep(30)
    r.click(60, row(3))                        # GAMES, up
    time.sleep(1.5)
    r.drag(60, row(3), 450, 260)
    time.sleep(20)
    r.click(400, row(4))                       # STinG 1.26.zip: caught on its way
    time.sleep(1.5)
    r.click(240, 73)
    time.sleep(10)
    keep(r, "screenshot", "screenshot.png")
    time.sleep(25)
    r.key(0x33, ctrl=True)                     # Settings (^,: Options' second entry is Sites since 2.5)
    time.sleep(2)
    r.click(140, 321)                          # the Gateway part
    r.move(600, 450)
    time.sleep(1.5)
    keep(r, "settings", "settings.png")
    r.key(0x61)                                # Undo: Cancel (Esc would empty a field)
    time.sleep(1.5)
    r.click(400, row(4))
    r.rclick(420, row(4))
    time.sleep(1.5)
    keep(r, "menu", "context-menu.png")
    r.key(K["ESC"])
finally:
    r.stop()
    m.stop()
    srv.close_all()

# an ST in high resolution, black and white
r, srv, m = session("ST-1:mono")
try:
    time.sleep(30)
    r.ctrl("k")
    time.sleep(2)
    r.key(K["RETURN"])
    time.sleep(15)
    r.click(400, row(1), double=True)
    time.sleep(6)
    r.click(400, row(1))
    time.sleep(1.5)
    r.click(240, 73)
    time.sleep(30)
    keep(r, "mono", "st-mono.png")
finally:
    r.stop()
    m.stop()
    srv.close_all()
