/* SPDX-License-Identifier: GPL-2.0-or-later
 * Copyright (C) 2026 AERA | Erez Yaary */
/*
 * library.c - Download to Library (decided 19 Dec 2026): the Library as a place
 * in the family Save dialog, through common's libsave.c and EFTPLIB.OVL
 * (libovl.mk; EMail's ui/library.c is the example). The Gateway is the one
 * of Settings (opt.gate); with none the place is hidden. Only a file of the
 * server's is stored, one at a time, from a copy in the cache folder.
 */
#include <string.h>
#include <stdio.h>
#include <stdlib.h>
#include "ui.h"
#include "libsave.h"
#include "charset.h"
#include "plat.h"
#include "tos.h"

extern const void *const lib_imports[];	/* build/libimp.c, mkovl.py's */
extern const unsigned long lib_imports_n, lib_imports_crc;

/* the memory a loaded Library leaves free at least: EFTP's own working memory on a 1 MB ST, 256 KB (LOADMAX's
   rule, guidelines 2.1); where the overlay doesn't fit the command is greyed */
#define LIB_FLOOR_KB 256L

static char cache[210], proposed[FP_LONG], ovl_path[210];
static LIBSAVE ls;

static void lib_log(const char *what, const char *a, const char *b)
{
	char t[300];
	snprintf(t, sizeof(t), "LIBRARY %s %s %s\n", what, a, b);
	nf_debug(t);
}

/* a name of the Library's (UTF-8) as the dialog draws it */
static void lib_shown(const char *utf8, char *out, int n)
{
	long len;
	char *a = cs_to_atari(utf8, (long)strlen(utf8), CS_UTF8, &len);
	snprintf(out, (size_t)n, "%s", a ? a : utf8);
	free(a);
}

static const char *lib_propose(void)
{
	return proposed[0] ? proposed : 0;
}

/* the name the Library place proposes: the file's own, long as it is, with the
   characters a Library name can't have turned into '_' */
static void library_name(const char *name)
{
	libsave_clean(name, proposed, sizeof(proposed));
}

/* the Library as a place in the next dialog (EFTPLIB.OVL loaded for it): 1, or 0 where it is hidden
   (no memory, no overlay: said in an alert, once a run). Called before the Save dialog opens; library_exit after */
static int library_setup(void)
{
	if (!cache[0]) {
		path_join(cache, sizeof(cache) - 1, opt.workdir, "lib");
		strcat(cache, "\\");
	}
	path_join(ovl_path, sizeof(ovl_path), opt.workdir, "eftplib.ovl");
	memset(&ls, 0, sizeof(ls));
	ls.host = opt.gate;
	ls.cache = cache;
	ls.ovl_path = ovl_path;
	ls.ovl_name = "EFTPLIB.OVL";
	ls.tag = "ELIB";
	ls.imports = lib_imports;
	ls.imports_n = &lib_imports_n;
	ls.imports_crc = &lib_imports_crc;
	ls.floor_kb = LIB_FLOOR_KB;
	ls.all_files = 1;
	ls.propose = lib_propose;
	ls.shown = lib_shown;
	ls.log = lib_log;
	return libsave_open(&ls);
}

/* ---------------- Download to Library ---------------- */

/* the memory free at a step, in KB, on the emulator's console (the rigs' proof of the floor, tests/hatari/library_test.py) */
static void lib_mem(const char *when)
{
	char t[60];
	snprintf(t, sizeof(t), "LIBRARY free %s %ld KB\n", when, (long)Malloc(-1L) / 1024L);
	nf_debug(t);
}

/* the command is greyed where the Library can't be offered (decided 19 Dec 2026): no Gateway address in
   Settings, no EFTPLIB.OVL beside the program (looked for once), or less memory than the overlay and the
   start's floor ask for (libsave.c's own check) */
int library_ready(void)
{
	static long size = -2;
	if (!ftp || running || !opt.gate[0])
		return 0;
	if (size == -2) {
		path_join(ovl_path, sizeof(ovl_path), opt.workdir, "eftplib.ovl");
		size = pf_exists(ovl_path) ? pf_size(ovl_path) : -1;
	}
	if (!files_one_file(SIDE_REMOTE))
		return 0;
	return size > 0 && (long)Malloc(-1L) - size - 40 * 1024L >= LIB_FLOOR_KB * 1024L;
}

/* the one file marked on the server's side, through the family Save dialog with the Library as a place
   (File > Download to Library..., the file pane's menu): a place of the Library is the file downloaded to
   the cache folder, as a row of the Transfers, and stored there when it is done; a folder of the Atari is a
   plain download to it. The overlay is loaded for the dialog and for the store only, never for the transfer */
void library_download(void)
{
	static const DL_TYPE all = { "All files", "" };
	static const FP_SPEC spec = { "Download to Library", "Save", "No folder saved to yet", 0, &all, 1 };
	static char dir[FP_PATH], recent[FP_RECENT][FP_PATH];
	const FENTRY *e = files_one_file(SIDE_REMOTE);
	char name[FP_LONG], path[300], rp[XRPATH], tmp[220], disp[80];
	void (*keep)(long);
	XITEM *x;
	long i, before;
	int lib;
	if (!ftp) {
		alert(1, "[1][Connect to a server first.][ OK ]");
		return;
	}
	if (!e || running)
		return;
	if (!check_line())
		return;
	library_name(e->name);
	tos_name(e->name, name, sizeof(name));	/* an Atari folder takes 8+3; the Library place proposes the long name itself */
	str_copy(disp, e->disp, sizeof(disp));
	rpath_join(rp, sizeof(rp), rcwd(), e->name);
	lib_mem("before");
	if (!library_setup()) {	/* the menu was ready, the load didn't go: the alert said why */
		libsave_close();
		return;
	}
	lib_mem("loaded");
	if (strncmp(dir, "LIB:", 4))
		str_copy(dir, ldir, sizeof(dir));
	if (!filepick_save(&spec, dir, recent, name, sizeof(name), path, sizeof(path), 0)) {
		libsave_close();
		return;
	}
	lib = libsave_path(path);
	if (lib) {
		str_copy(tmp, libsave_temp(&ls), sizeof(tmp));
		pf_remove(tmp);
	} else {
		str_copy(tmp, path, sizeof(tmp));
	}
	libsave_close();		/* given back before the transfer: the floor is the transfer's */
	lib_mem("given back");
	keep = xfer_changed;
	xfer_changed = 0;
	before = xn;
	x = xfer_add(XD_DOWN, 0, rp, tmp, disp, e->size, e->mtime, e->wall,
		     lib ? 0 : is_text(e->name, cur_site));	/* the Library keeps a file as the server has it */
	xfer_changed = keep;
	if (!x) {
		if (xn != before && keep)
			keep(-1);
		return;
	}
	queue_run();
	if (!lib)
		return;
	for (i = 0; i < xn && strcmp(xq[i].local, tmp); i++)
		;
	if (i < xn && xq[i].state == XS_DONE) {
		if (library_setup()) {
			int r;
			lib_mem("store");
			r = libsave_store(tmp, path);
			libsave_close();
			lib_mem("stored");
			if (r > 0) {
				pf_remove(tmp);
				status("Stored in the Library.");
			}
		} else {
			alert(1, "[1][The Library can't be reached now.|The file is kept as|%s][ OK ]", tmp);
		}
	} else {
		/* stopped or failed: no row left that would go on into the cache, not to the Library */
		if (i < xn)
			xfer_remove(i);
		pf_remove(tmp);
		queue_changed(-1);
	}
}
