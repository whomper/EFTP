#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 AERA | Erez Yaary
"""An object's functions in a release's order, at link time.

The apps link with -ffunction-sections, so each function is a section of
its own (.text.NAME), and GCC emits them in an order of its own. When
shared code gains a function in the middle of a file (common's libc.c,
26 Nov 2026), the functions after it move by different amounts, and no
pad between objects can put them back where the speed rig measured them.
This puts them back:

  linkorder.py dump MAP OBJ > ORDER
      OBJ's .text sections in MAP's address order, one a line (MAP a
      release's link map, ld -Map; OBJ as the map names it, build/libc.o)

  linkorder.py partial ORDER OUT [--subalign]
      a script for ld -r (OUT) that makes one object's .text sections one
      .text section, those ORDER names first, in its order, then the rest
      (functions new since): the object keeps its place in the link, and
      its code inside is as it was in the release ORDER came from

  linkorder.py script BASE OUT ORDER OBJ... -- LINKED...
      BASE (common/atari/link.ld) with its *(.text .text.*) line made one
      line per LINKED object, in link order, so every object stays where
      it is; for each OBJ named, its sections in ORDER's order first, then
      any it has that ORDER doesn't name (functions new since: they go to
      the object's end, or are dropped by --gc-sections when unused)

One ORDER file per object (OBJ.order next to it); the object's name in
LINKED is matched by its file name. In an ORDER file, a line +N is N bytes
of gap (partial only), and a line starting # a note.
"""
import os
import re
import sys


def dump(mapfile, obj):
    text = open(mapfile).read()
    found = []
    for m in re.finditer(r"^ (\.text\.\S+)\s*\n?\s+0x([0-9a-f]+)\s+0x([0-9a-f]+)\s+(\S+)", text, re.M):
        if m.group(4) == obj and int(m.group(3), 16):
            found.append((int(m.group(2), 16), m.group(1)))
    for _, name in sorted(found):
        print(name)


def script(base, out, orders, linked):
    text = open(base).read()
    line = "    *(.text .text.*)\n"
    if text.count(line) != 1:
        sys.exit("linkorder.py: %s has no single '*(.text .text.*)' line" % base)
    named = {}
    for path in orders:
        obj = os.path.basename(path)[:-len(".order")]
        named[obj] = [s.strip() for s in open(path) if s.strip() and not s.startswith(("#", "+"))]
    rows = []
    for o in linked:
        name = os.path.basename(o)
        if name in named:
            rows.append("    *%s(%s)\n" % (name, " ".join(named[name])))
        rows.append("    *%s(.text .text.*)\n" % name)
    rows.append(line)              # anything not named (libgcc's)
    open(out, "w").write(text.replace(line, "".join(rows)))


def partial(order, out, subalign=False):
    names = [s.strip() for s in open(order) if s.strip() and not s.startswith("#")]
    # a line +N: N bytes of gap there (a function before it grew since,
    # and the ones after it go to their place modulo 256 again)
    rows = "".join("    . += %d;\n" % int(n[1:]) if n.startswith("+") else "    *(%s)\n" % n for n in names)
    # --subalign: the functions at their 2-byte alignment, as when they
    # were sections of their own (the merged section would take 4, and
    # the object start 2 bytes later than the release had it)
    open(out, "w").write("/* made by tools/linkorder.py from %s */\nSECTIONS\n{\n  .text :%s {\n%s    *(.text .text.*)\n  }\n}\n"
                         % (os.path.basename(order), " SUBALIGN(2)" if subalign else "", rows))


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) == 3 and a[0] == "dump":
        dump(a[1], a[2])
    elif len(a) in (3, 4) and a[0] == "partial":
        partial(a[1], a[2], a[3:] == ["--subalign"])
    elif len(a) >= 5 and a[0] == "script" and "--" in a:
        k = a.index("--")
        script(a[1], a[2], a[3:k], a[k + 1:])
    else:
        sys.exit(__doc__)
