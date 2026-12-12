#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 AERA | Erez Yaary
"""EFTP's corpus of server listings (guidelines 1.7): folder listings as
the servers users reach send them, each in a typical size and a heavy one,
written into DIR (build/corpus) with a manifest of what each must give.

    mklistings.py DIR

The listings are made here to match the real servers' formats line for
line (the columns, the dates, the links, the names they allow); no real
server's listing and no one's files are copied. docs/DEVELOPING.md,
Corpus, lists each case and what it exercises. `make test` parses them
all with the core's parsers (tests/unit.c --corpus) and checks the counts,
the folders and the names against the manifest.
"""
import os
import random
import sys

WORDS = ("aurora harbour kite meadow pixel plasma raster sprite starfield sunset tunnel vector "
         "chip demo disk font game intro music paint scroll sound tracker voxel").split()
EXT = ("zip", "lzh", "st", "msa", "prg", "tos", "txt", "png", "gif", "mod", "snd", "pdf")
# names as people give them: spaces, capitals, several dots, accents (UTF-8)
ODD = ["Read Me First.txt", "Demo Disk 1.st", "v1.2.3-final.tar.gz", "Café Photos",
       "Übersicht 2026.pdf", "naïve-art.png", "100% Atari.txt", "a,b;c.txt", "#notes#",
       "--dash-first.txt", "UPPER.TXT", "mixed Case.Txt"]
MON = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()


def names(rnd, n):
    out, seen = [], set()
    for x in ODD:
        if len(out) < n:
            out.append(x)
            seen.add(x.lower())
    while len(out) < n:
        x = "%s-%s-%d.%s" % (rnd.choice(WORDS), rnd.choice(WORDS), rnd.randrange(1, 9999), rnd.choice(EXT))
        if x.lower() not in seen:
            seen.add(x.lower())
            out.append(x)
    return out


def entries(rnd, n):
    """n entries: about one in eight a folder, one in forty a link"""
    out = []
    for i, nm in enumerate(names(rnd, n)):
        k = "d" if (i % 8 == 3 or nm == "Café Photos") else ("l" if i % 40 == 17 else "-")
        if k == "d":
            nm = nm.rsplit(".", 1)[0] if "." in nm and nm != "v1.2.3-final.tar.gz" else nm
        out.append((k, nm, 4096 if k == "d" else rnd.randrange(0, 40 * 1024 * 1024),
                    rnd.randrange(2019, 2027), rnd.randrange(1, 13), rnd.randrange(1, 29),
                    rnd.randrange(0, 24), rnd.randrange(0, 60)))
    # one name only once (case and all), as the servers have them
    seen, uniq = set(), []
    for e in out:
        if e[1] not in seen:
            seen.add(e[1])
            uniq.append(e)
    return uniq


def unix_date(y, mo, d, h, mi):
    # ls: this year's (within six months) with the time, older with the year
    return ("%s %2d %02d:%02d" % (MON[mo - 1], d, h, mi)) if y == 2026 else ("%s %2d  %d" % (MON[mo - 1], d, y))


def vsftpd(es):
    """vsftpd 3.0 (Debian, a Raspberry Pi): 'ftp ftp' owners, no total line"""
    out = []
    for k, nm, size, y, mo, d, h, mi in es:
        mode = {"d": "drwxr-xr-x", "l": "lrwxrwxrwx", "-": "-rw-r--r--"}[k]
        tail = nm + (" -> ../shared/" + nm if k == "l" else "")
        out.append("%s %4d %-8s %-8s %12d %s %s" % (mode, 2 if k == "d" else 1, "ftp", "ftp",
                                                  size if k != "l" else len(nm) + 10, unix_date(y, mo, d, h, mi), tail))
    return out


def proftpd(es):
    """ProFTPD 1.3 (a web host): a total line, long owner and group names"""
    out = ["total %d" % (len(es) * 8)]
    for k, nm, size, y, mo, d, h, mi in es:
        mode = {"d": "drwxr-x---", "l": "lrwxrwxrwx", "-": "-rw-r-----"}[k]
        tail = nm + (" -> releases/" + nm if k == "l" else "")
        out.append("%s %3d %-10s %-10s %10d %s %s" % (mode, 3 if k == "d" else 1, "webuser", "www-data",
                                                   size if k != "l" else 9, unix_date(y, mo, d, h, mi), tail))
    return out


def nas(es):
    """a NAS's FTP service (DSM style): every bit set, owner and group by name, UTF-8 names"""
    out = []
    for k, nm, size, y, mo, d, h, mi in es:
        if k == "l":
            k = "-"
        mode = "drwxrwxrwx" if k == "d" else "-rwxrwxrwx"
        out.append("%s   1 %-8s %-8s %12d %s %s" % (mode, "admin", "users", size, unix_date(y, mo, d, h, mi), nm))
    return out


def iis(es):
    """IIS (Windows): MS-DOS style, 12-hour times, <DIR>"""
    out = []
    for k, nm, size, y, mo, d, h, mi in es:
        if k == "l":
            k = "-"
        ap = "AM" if h < 12 else "PM"
        h12 = h % 12 or 12
        stamp = "%02d-%02d-%02d  %02d:%02d%s" % (mo, d, y % 100, h12, mi, ap)
        if k == "d":
            out.append("%s       <DIR>          %s" % (stamp, nm))
        else:
            out.append("%s %20d %s" % (stamp, size, nm))
    return out


def mlsd(es, server):
    """MLSD: Pure-FTPd's facts (type, size, modify, UNIX.mode) or FileZilla Server's (perm too)"""
    out = ["type=cdir;modify=20261201120000;perm=flcdmpe; ."] if server == "filezilla" else []
    for k, nm, size, y, mo, d, h, mi in es:
        t = "dir" if k == "d" else ("OS.unix=symlink" if k == "l" and server == "pure" else "file")
        when = "%04d%02d%02d%02d%02d%02d" % (y, mo, d, h, mi, 7)
        if server == "pure":
            facts = "type=%s;%smodify=%s;UNIX.mode=%s;" % (
                t, "" if k == "d" else "size=%d;" % size, when, "0755" if k == "d" else "0644")
        else:
            facts = "type=%s;modify=%s;%sperm=%s;" % (t, when, "" if k == "d" else "size=%d;" % size,
                                                       "flcdmpe" if k == "d" else "adfrw")
        out.append(facts + " " + nm)
    return out


# the cases: (file, parser, utf8, server, size)
CASES = [("vsftpd-typical", "list", 1, vsftpd, 60), ("vsftpd-heavy", "list", 1, vsftpd, 3000),
         ("proftpd-typical", "list", 1, proftpd, 80), ("proftpd-heavy", "list", 1, proftpd, 2500),
         ("nas-typical", "list", 1, nas, 120),
         ("iis-typical", "list", 0, iis, 50), ("iis-heavy", "list", 0, iis, 2000),
         ("pureftpd-mlsd-typical", "mlsd", 1, lambda es: mlsd(es, "pure"), 70),
         ("pureftpd-mlsd-heavy", "mlsd", 1, lambda es: mlsd(es, "pure"), 3000),
         ("filezilla-mlsd-typical", "mlsd", 1, lambda es: mlsd(es, "filezilla"), 60)]


def main():
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "MANIFEST"), "w") as man:
        for i, (name, parser, utf8, fmt, n) in enumerate(CASES):
            rnd = random.Random(1000 + i)               # the same corpus every time
            es = entries(rnd, n)
            if fmt in (iis,):                           # (no UTF-8 in IIS's DOS listing here)
                es = [e for e in es if all(ord(c) < 128 for c in e[1])]
            lines = fmt(es)
            with open(os.path.join(out, name + ".txt"), "w", encoding="utf-8", newline="") as f:
                f.write("".join(l + "\r\n" for l in lines))
            dirs = sum(1 for e in es if e[0] == "d")
            # MANIFEST: file parser utf8 entries folders first-name last-name
            man.write("%s.txt %s %d %d %d %s|%s\n" % (name, parser, utf8, len(es), dirs, es[0][1], es[-1][1]))
    print("corpus: %d listings in %s" % (len(CASES), out))


if __name__ == "__main__":
    main()
