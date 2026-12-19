# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 AERA | Erez Yaary
"""Drive EFTP (as EMail) in the Hatari emulator: an X display (Xvfb), Hatari's
command FIFO for keys and screenshots, xdotool for the mouse.
Adapted from Claude ST's recording rig (whomper/atari_claude).
"""
import os
import shutil
import stat
import subprocess
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "common", "tools"))
import machines  # noqa: E402

# EFTP is tested alone (guidelines 1.2, Erez, 8 Nov 2026): no other AERA
# program or accessory beside it. AERA_WITH_ACCS would have machines.py
# fetch the others' accessories; the family checks (the hub's acc_all.py)
# are where they run together.
os.environ.pop("AERA_WITH_ACCS", None)

# the family's test machines (common/tools/machines.py): one EFTP.PRG on
# every one, TLS.OVL next to it (a Direct connection on the TT and the
# Falcons; an ST never loads it). On the FireBee stand-in (a 68060 with
# FireTOS's _CF_) EFTP.PRG names the FireBee package and goes
# (firebee_test.py): the FireBee build's ColdFire code runs on a FireBee, not on a 68060;
# on the CT63 stand-in (a 68060 Falcon) it loads tls060.ovl
PRG = {"ST": "eftp.prg", "ST-1": "eftp.prg", "ST-2": "eftp.prg", "STE": "eftp.prg", "TT": "eftp.prg", "Falcon": "eftp.prg",
       "Falcon-4": "eftp.prg", "FireBee": "eftp.prg", "CT63": "eftp.prg"}


def machine(spec, work):
    """the machine named spec (ST-1, ST:med, TT, Falcon:256...), its C: in
    work/hd; with .prg, the program that runs on it (EFTP.PRG)"""
    m = machines.Machine(spec, os.path.join(work, "hd"))
    m.prg = PRG[m.name]
    return m

# ST scancodes (US layout)
SCAN = {c: i for i, c in enumerate("1234567890-=", 2)}
SCAN.update({c: i for i, c in enumerate("qwertyuiop[]", 16)})
SCAN.update({c: i for i, c in enumerate("asdfghjkl;'`", 30)})
SCAN.update({c: i for i, c in enumerate("zxcvbnm,./", 44)})
SCAN[" "] = 57
SCAN["\\"] = 43
SHIFTED = {"!": "1", "@": "2", "#": "3", "$": "4", "%": "5", "^": "6", "&": "7", "*": "8",
           "(": "9", ")": "0", "_": "-", "+": "=", ":": ";", '"': "'", "<": ",", ">": ".",
           "?": "/", "{": "[", "}": "]", "|": "\\", "~": "`"}

K = dict(RETURN=0x1c, ESC=0x01, TAB=0x0f, BACKSPACE=0x0e, DELETE=0x53, UP=0x48, DOWN=0x50,
         LEFT=0x4b, RIGHT=0x4d, HOME=0x47, HELP=0x62, F10=0x44, CTRL=0x1d, SHIFT=0x2a, ALT=0x38)


class Rig:
    def __init__(self, work, tos, machine="falcon", display=None, serial=None, extra=(),
                 auto="C:\\EFTP.PRG"):
        """tos: an EmuTOS image, or a machine() from machines.py, which
        then gives the machine, its TOS, screen and C: (machine is unused).
        display: EFTP_DISPLAY, else :99 (several rigs at once)"""
        display = display or os.environ.get("EFTP_DISPLAY", ":99")
        self.work, self.tos, self.display = work, tos, display
        self.env = dict(os.environ, DISPLAY=display, SDL_AUDIODRIVER="dummy", SDL_VIDEODRIVER="x11")
        self.fifo = os.path.join(work, "cmd.fifo")
        self.shots = os.path.join(work, "shots")
        os.makedirs(self.shots, exist_ok=True)
        self.win = None
        self.xvfb = machines.xvfb(display)     # once it answers (a fixed second was too short on CI)
        args = ["hatari", "-w", "--statusbar", "no", "--borders", "no", "--zoom", "1"]
        if isinstance(tos, machines.Machine):
            args += tos.args()
            self.env = tos.env(self.env)
        else:
            args += ["--confirm-quit", "no", "--tos", tos, "--machine", machine,
                     "--harddrive", os.path.join(work, "hd"), "--sound", "off"]
            if machine == "falcon":
                args += ["--monitor", "vga", "--dsp", "none"]
        args += ["--fast-boot", "yes", "--natfeats", "yes", "--cmd-fifo", self.fifo,
                 "--screenshot-dir", self.shots, "--log-level", "warn"]
        if auto:
            args += ["--auto", auto]
        if serial:
            args += ["--rs232-out", serial[0], "--rs232-in", serial[1]]
        args += list(extra)
        args += os.environ.get("EFTP_HATARI_ARGS", "").split()   # e.g. "--trace gemdos" for a measurement
        self.log = open(os.path.join(work, "hatari.log"), "w")
        self.proc = subprocess.Popen(args, env=self.env, stdout=self.log, stderr=subprocess.STDOUT)

    def cmd(self, *args):
        for _ in range(200):
            if os.path.exists(self.fifo) and stat.S_ISFIFO(os.stat(self.fifo).st_mode):
                break
            time.sleep(0.1)
        else:
            raise RuntimeError("Hatari's command FIFO never appeared")
        with open(self.fifo, "w") as f:
            f.write(" ".join(args) + "\n")
        time.sleep(0.05)

    def key(self, scancode, shift=False, ctrl=False, alt=False):
        for on, k in ((ctrl, K["CTRL"]), (shift, K["SHIFT"]), (alt, K["ALT"])):
            if on:
                self.cmd("hatari-event", "keydown", str(k))
        self.cmd("hatari-event", "keypress", "0x%02x" % scancode)
        for on, k in ((alt, K["ALT"]), (shift, K["SHIFT"]), (ctrl, K["CTRL"])):
            if on:
                self.cmd("hatari-event", "keyup", str(k))
        time.sleep(0.08)

    def ctrl(self, letter):
        self.key(SCAN[letter], ctrl=True)

    def type(self, text, pace=0.08):
        for ch in text:
            if ch in SHIFTED:
                self.key(SCAN[SHIFTED[ch]], shift=True)
            elif ch.isupper():
                self.key(SCAN[ch.lower()], shift=True)
            elif ch == "\n":
                self.key(K["RETURN"])
            else:
                self.key(SCAN[ch])
            time.sleep(pace)

    def shot(self, name, wait=0.6):
        """Save a screenshot as shots/NAME.png and return its path."""
        before = set(os.listdir(self.shots))
        self.cmd("hatari-shortcut", "screenshot")
        for _ in range(100):
            new = [f for f in set(os.listdir(self.shots)) - before if f.startswith("grab")]
            if new:
                time.sleep(wait)
                dst = os.path.join(self.shots, name + ".png")
                shutil.move(os.path.join(self.shots, new[0]), dst)
                return dst
            time.sleep(0.1)
        raise RuntimeError("no screenshot")

    # ---- mouse ----
    def xdo(self, *args):
        return subprocess.run(["xdotool", *args], env=self.env, capture_output=True, text=True).stdout

    def window(self):
        for _ in range(100):
            if self.win:
                break
            found = (self.xdo("search", "--name", "Hatari") or self.xdo("search", "--class", "hatari")).split()
            if found:
                self.win = found[0]
            else:
                time.sleep(0.2)
        if not self.win:
            raise RuntimeError("no Hatari window")
        geo = dict(l.split("=") for l in self.xdo("getwindowgeometry", "--shell", self.win).split())
        return int(geo["X"]), int(geo["Y"])

    def move(self, x, y, secs=0.4):
        wx, wy = self.window()
        loc = dict(l.split("=") for l in self.xdo("getmouselocation", "--shell").split())
        x0, y0, x1, y1 = int(loc["X"]), int(loc["Y"]), wx + x, wy + y
        steps = max(8, int(secs / 0.02))
        for i in range(1, steps + 1):
            t = i / steps
            self.xdo("mousemove", str(int(x0 + (x1 - x0) * t)), str(int(y0 + (y1 - y0) * t)))
            time.sleep(secs / steps)
        time.sleep(0.15)

    def click(self, x=None, y=None, double=False):
        if x is not None:
            self.move(x, y)
        # held for a moment each time, as a hand does: a press of no
        # length at all can fall between two looks at the mouse
        for i in range(2 if double else 1):
            self.xdo("mousedown", "1")
            time.sleep(0.07)
            self.xdo("mouseup", "1")
            time.sleep(0.09)
        time.sleep(0.3)

    def drag(self, x1, y1, x2, y2, secs=0.6):
        """press at (x1, y1), move to (x2, y2), release"""
        self.move(x1, y1)
        self.xdo("mousedown", "1")
        time.sleep(0.2)
        self.move(x2, y2, secs)
        time.sleep(0.2)
        self.xdo("mouseup", "1")
        time.sleep(0.4)

    def rclick(self, x=None, y=None):
        if x is not None:
            self.move(x, y)
        self.xdo("click", "3")
        time.sleep(0.5)

    def stop(self):
        self.proc.terminate()
        try:
            self.proc.wait(5)
        except Exception:
            self.proc.kill()
        # gone before the next rig looks for a display (a dying Xvfb's socket
        # still answers, and Hatari then finds no X: font_test's second boot)
        machines.xvfb_stop(self.xvfb)
        self.xvfb = None
