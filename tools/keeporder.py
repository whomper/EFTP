#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 AERA | Erez Yaary
"""An object's ORDER file for linkorder.py partial, from a release's link
map and today's: its functions in the release's order, each where it was;
one whose size has changed since (or that has gone) is a gap of its old
size (+N), so the ones after it keep their places, and its new code goes
to the object's end (linkorder.py puts what ORDER doesn't name there).

    keeporder.py RELEASE.map NOW.map OBJ > OBJ.order
"""
import re
import sys


def load(path, obj):
    out = []
    for m in re.finditer(r"^ (\.text\.\S+)\s*\n?\s+0x([0-9a-f]+)\s+0x([0-9a-f]+)\s+(\S+)", open(path).read(), re.M):
        if m.group(4) == obj and int(m.group(3), 16) and int(m.group(2), 16):   # not discarded (0)
            out.append((int(m.group(2), 16), m.group(1), int(m.group(3), 16)))
    return sorted(out)


if len(sys.argv) != 4:
    sys.exit(__doc__)
then = load(sys.argv[1], sys.argv[3])
now = {n: s for _, n, s in load(sys.argv[2], sys.argv[3])}
rows = ["# %s in the order and places of %s (tools/keeporder.py)" % (sys.argv[3], sys.argv[1].split("/")[-1])]
pos = None
for addr, name, size in then:
    if pos is not None and addr > pos:
        rows.append("+%d" % (addr - pos))   # the alignment between them, as it was
    if now.get(name) == size:
        rows.append(name)
    else:
        rows.append("+%d" % size)           # changed since: its old room kept
    pos = addr + size
while rows and rows[-1].startswith("+"):
    rows.pop()                              # after the last one kept, a gap keeps nothing
print("\n".join(rows))
