/* SPDX-License-Identifier: GPL-2.0-or-later
 * Copyright (C) 2026 AERA | Erez Yaary */
/*
 * setair.c - Settings' row of air (the guidelines' Settings, decided
 * 2 Dec 2026; common's settings_crowded, for EFTP's own dialog): a page's
 * objects lie in the pages' area and end a full row above Cancel and OK.
 * Told to the rigs only (NATFEATS=1), in EFTP.LOG: the emulator's console
 * (nf_debug) isn't otherwise linked in the shipped build, and taking it
 * moved all the code by 240 bytes. A file of its own, linked last (the
 * Makefile's LAST): GCC orders a file's functions as it likes, and in
 * dialogs.c it moved the code after it.
 */
#include <stdio.h>
#include <string.h>
#include "ui.h"

/* an object's place in the tree's coordinates: its own and its parents' */
static void obj_abs(const OBJECT *t, short i, short *x, short *y)
{
	short j = i, n;
	*x = t[i].ob_x;
	*y = t[i].ob_y;
	for (;;) {
		n = t[j].ob_next;
		if (n < 0)
			return;
		if (t[n].ob_tail == j) {	/* j is the last child: n its parent */
			*x += t[n].ob_x;
			*y += t[n].ob_y;
			if (n == 0)
				return;
		}
		j = n;
	}
}

/* page p's objects (page_of[i] == p) that reach into the row of air above
   Cancel and OK, or out of the pages' area (area: its box, under the
   page's title and right of the list's line): 0 is right. In the log as
   "SETTINGS-CROWDED page N count". The page's first object, its own box
   that holds the rest, aside */
void settings_air(const OBJECT *t, short nobj, const short *page_of, short p, short area, short cancel)
{
	short i, n = 0, pg = 0, x, y, ax, ay, bx, by;
	char b[40];
	obj_abs(t, area, &ax, &ay);
	obj_abs(t, cancel, &bx, &by);
	for (i = 1; i < nobj; i++) {
		if (page_of[i] != p)
			continue;
		if (!pg) {
			pg = i;
			continue;
		}
		obj_abs(t, i, &x, &y);
		if (y < ay || x < ax || y + t[i].ob_height > by - gl_hchar || x + t[i].ob_width > ax + t[area].ob_width)
			n++;
	}
	snprintf(b, sizeof(b), "SETTINGS-CROWDED page %d %d", p, n);
	conn_log("EFTP", " -- ", b, (long)strlen(b));
}
