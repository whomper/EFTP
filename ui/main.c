/* SPDX-License-Identifier: GPL-2.0-or-later
 * Copyright (C) 2026 AERA | Erez Yaary */
/*
 * main.c - EFTP: start-up, the menu bar, the event loop, connecting,
 * and the commands behind menus, keys and the toolbar. Laid out as
 * EMail's main.c.
 */
#include <string.h>
#include <stdio.h>
#include <stdlib.h>
#include "ui.h"
#include "offpage.h"
#include "panebar.h"
#include "colours.h"
#include "conn.h"
#include "secret.h"
#include "../src/plat.h"
#include "util.h"
#include "tls.h"
#include "tlsovl.h"
#include "crash.h"
#include "help.h"
#include "av.h"
#include "clip.h"
#include "dd.h"
#include "aboutbox.h"
#include "mbar.h"
#include "dialog.h"
#include "notify.h"
#include "tooltip.h"
#include "../src/version.h"

short vdi_h, cw, ch, scr_w, scr_h, desk_x, desk_y, desk_w, desk_h, planes;
short gl_wchar, gl_hchar;
short ap_id;
static short quit;
static SITE quick;			/* a quick connect's site, kept aside */
static SITE conn_site;			/* the site connected to */

/* ---------------- help ---------------- */

/* the Help key: the user guide, EFTP.HYP, in EHypView or ST-Guide
   (common/ui/help.c), else an alert saying how to get a viewer, which
   can show the keys instead */
static void help_key_pressed(void)
{
	if (help_key(opt.workdir, "eftp.hyp", 0, "Keys"))
		dlg_shortcuts();
}

/* ---------------- menu ---------------- */

/* the menu bar, built by the AERA programs' shared builder
   (common/ui/mbar.c): titles, items, shortcuts, commands */
static const MBAR_ITEM m_desk[] = {
	{ "About EFTP...", 0, C_ABOUT },
	{ 0, 0, 0 }
};
static const MBAR_ITEM m_file[] = {
	{ "Quick connect...", 0, C_QUICK },
	{ "Disconnect", "^D", C_DISCONNECT },
	{ "-", 0, 0 },
	{ "Download to Library...", 0, C_DLLIB },
	{ "-", 0, 0 },
	{ "Quit", "^Q", C_QUIT },
	{ 0, 0, 0 }
};
/* a menu for each side, so it is clear which files a command is for;
   the keys act on the pane that has the keyboard */
static const MBAR_ITEM m_local[] = {
	{ "Upload", "^T", C_UPLOAD },
	{ "-", 0, 0 },
	{ "New folder...", "^N", C_LNEWFOLDER },
	{ "Rename...", "^E", C_LRENAME },
	{ "Delete...", "Del", C_LDELETE },
	{ "-", 0, 0 },
	{ "Refresh", "^R", C_LREFRESH },
	{ 0, 0, 0 }
};
static const MBAR_ITEM m_remote[] = {
	{ "Download", "^T", C_DOWNLOAD },
	{ "-", 0, 0 },
	{ "New folder...", "^N", C_RNEWFOLDER },
	{ "Rename...", "^E", C_RRENAME },
	{ "Delete...", "Del", C_RDELETE },
	{ "Permissions...", "^I", C_CHMOD },
	{ "-", 0, 0 },
	{ "Refresh", "^R", C_RREFRESH },
	{ 0, 0, 0 }
};
static const MBAR_ITEM m_edit[] = {
	{ "Cut", "^X", C_CUT },
	{ "Copy", "^C", C_COPY },
	{ "Paste", "^V", C_PASTE },
	{ "-", 0, 0 },
	{ "Select all", "^A", C_SELALL },
	{ 0, 0, 0 }
};
static const MBAR_ITEM m_xfer[] = {
	{ "Retry the failed ones", 0, C_RETRY },
	{ "Clear the finished ones", 0, C_CLEARDONE },
	{ "Clear the list", 0, C_CLEARALL },
	{ "-", 0, 0 },
	{ "Server messages", "^L", C_LOG },
	{ 0, 0, 0 }
};
/* sites in Options, before Settings, as accounts in every app (D13);
   Settings, Font, a line, the ticks (MENUS 1.5) */
static const MBAR_ITEM m_opts[] = {
	{ "Sites...", "^K", C_SITES },
	{ "Settings...", "^,", C_SETTINGS },
	{ "Font...", 0, C_FONT },
	{ "-", 0, 0 },
	{ "Show hidden files", 0, C_HIDDEN },
	{ "Direct connection", 0, C_FALCON },
	{ "Write a log", 0, C_PLOG },
	{ 0, 0, 0 }
};
static const MBAR_ITEM m_help[] = {
	{ "EFTP help", "Help", C_HELP },
	{ "Keys...", 0, C_KEYS },
	{ 0, 0, 0 }
};

static const MBAR_TITLE bar[] = {
	{ " EFTP ", m_desk },
	{ " File ", m_file },
	{ " Edit ", m_edit },
	{ " Local ", m_local },
	{ " Remote ", m_remote },
	{ " Transfers ", m_xfer },
	{ " Options ", m_opts },
	{ " Help ", m_help },
	{ 0, 0 }
};

static MBAR mb;

/* the menu entries' objects, found once; and the AES asked only for a
   change: menu_update runs after every key and click, and its searches
   of the bar alone took an ST 30 ms of a click (26 Oct 2026) */
static short obj_of(short cmd)
{
	static short o[C_KEYS + 1], known;
	if (!known) {
		short c;
		for (c = 0; c <= C_KEYS; c++)
			o[c] = mbar_object(&mb, c);
		known = 1;
	}
	return cmd >= 0 && cmd <= C_KEYS ? o[cmd] : -1;
}

/* a menu item greyed or ticked in the menu's tree itself, as the AES's
   menu_ienable and menu_icheck do for an item (TOS, EmuTOS, MagiC and
   XaAES read the item's state when its menu drops down; a title is never
   changed here): one AES call an item cost an 8 MHz ST 80 ms when a run
   greyed some 30 of them at its start and again at its end (13 Nov 2026) */
static void enable(short cmd, int on)
{
	short i = obj_of(cmd);
	if (i >= 0) {
		if (on)
			mb.tree[i].ob_state &= ~DISABLED;
		else
			mb.tree[i].ob_state |= DISABLED;
	}
}

static void check(short cmd, int on)
{
	short i = obj_of(cmd);
	if (i >= 0) {
		if (on)
			mb.tree[i].ob_state |= CHECKED;
		else
			mb.tree[i].ob_state &= ~CHECKED;
	}
}

static int focus_side(void)
{
	WIN *f = win_focused();
	return f == &w_remote ? SIDE_REMOTE : SIDE_LOCAL;
}

static int during_run(short cmd);
static void command(short cmd);
static int shortcut(short kstate, short key);
static void wait_release(void);

void menu_update(void)
{
	int side = focus_side(), n = (int)files_count(side);
	int nl = (int)files_count(SIDE_LOCAL), nr = (int)files_count(SIDE_REMOTE);
	static int was_running;
	if (running || was_running) {
		/* while a run goes nothing in the menus can start: they are
		   greyed, their keys dropped; Stop (and Esc) stay (D19) */
		const MBAR_TITLE *t;
		const MBAR_ITEM *it;
		for (t = bar; t->title; t++)
			for (it = t->items; it->text; it++)
				if (it->cmd)
					enable(it->cmd, !running || during_run(it->cmd));
		was_running = running;
		if (running) {
			enable(C_TRANSFER, ftp && n > 0);
			enable(C_UPLOAD, ftp && nl > 0);
			enable(C_DOWNLOAD, ftp && nr > 0);
			return;
		}
	}
	enable(C_CUT, 0);		/* in dialogs only: no text in the window */
	enable(C_COPY, side_of(win_focused()) >= 0);
	enable(C_PASTE, 0);
	enable(C_DISCONNECT, ftp != 0);
	enable(C_TRANSFER, ftp && n > 0);
	enable(C_NEWFOLDER, side == SIDE_REMOTE ? ftp != 0 : ldir[0] != 0);
	enable(C_RENAME, n == 1);
	enable(C_DELETE, n > 0);
	enable(C_UPLOAD, ftp && nl > 0);
	enable(C_LNEWFOLDER, ldir[0] != 0);
	enable(C_LRENAME, nl == 1);
	enable(C_LDELETE, nl > 0);
	enable(C_DOWNLOAD, ftp && nr > 0);
	enable(C_DLLIB, library_ready());
	enable(C_RNEWFOLDER, ftp != 0);
	enable(C_RRENAME, ftp && nr == 1);
	enable(C_RDELETE, ftp && nr > 0);
	enable(C_RREFRESH, ftp != 0);
	enable(C_CHMOD, ftp && nr == 1);
	enable(C_RETRY, xfer_count(XS_FAIL) + xfer_count(XS_STOP) > 0);
	enable(C_CLEARDONE, xfer_count(XS_DONE) + xfer_count(XS_SKIP) > 0);
	enable(C_CLEARALL, xn > 0);
	check(C_HIDDEN, opt.hidden);
	check(C_LOG, show_log);
	check(C_PLOG, opt.log);
	check(C_FALCON, opt.falcon);
}

/* keeps the code after it where it was (the speed rig's layout): Download to Library's line in menu_update made it 14 bytes longer */
void __attribute__((used, noinline)) layout_pad1(void) { __asm__ volatile(".space 240"); }

/* ---------------- Direct connection ----------------
 * FTPS with TLS on the Atari itself (TLS.OVL: BearSSL, RSA on the DSP),
 * as in EMail and ECal: a 68030 does a handshake in seconds, an 8 MHz
 * ST would take minutes. Off, FTPS goes through the AERA Gateway. TLS.OVL
 * is loaded as it is switched on, so what is wrong is said at once (the
 * guidelines, 7.4). */
int falcon_mode_set(int on)
{
	if (on) {
		char err[120];
		if (get_cookie(0x5F435055L) < 20) {	/* _CPU */
			alert(1, "[3][A Direct connection needs a|68020 or better (TT, Falcon):|this Atari is too slow for TLS.][ OK ]");
			return 0;
		}
		if (!tls_ovl_load(err, sizeof(err))) {	/* missing, damaged, another version */
			conn_log("TLS", " -- ", err, strlen(err));
			alert(1, "[3][%s.][ OK ]", err);
			return 0;
		}
		if (!pf_exists(conn_cacert)) {
			alert(1, "[3][A Direct connection needs the|root certificates: put CACERT.PEM|and ROOTS.DAT next to EFTP.PRG.][ OK ]");
			return 0;
		}
	}
	opt.falcon = (short)on;
	falcon_dsp_init();
	return 1;
}

/* ---------------- status and helpers ---------------- */

void status(const char *msg)
{
	char tmp[120];
	crash_note(msg);		/* for CRASH.LOG, should EFTP crash */
	snprintf(tmp, sizeof(tmp), " %s", msg);
	main_status(*msg ? tmp : "");
}

void busy(int on)
{
	graf_mouse(on ? BUSYBEE : ARROW, 0);
}

void bell(void)
{
	Cconws("\007");
}

static void set_logging(void)
{
	conn_log_flush();
	if (opt.log)
		path_join(conn_logfile, sizeof(conn_logfile), opt.workdir, "eftp.log");
	else
		conn_logfile[0] = 0;
}

/* the AES in the log, at start: which way double clicks are counted
   (common gem.c evnt_multi_ asks a multitasking AES for two clicks).
   For a report from MagiC, 9 Nov 2026, where nothing here can run */
static void log_aes(void)
{
	char t[100];
	short magx = get_cookie(0x4D616758L) != 0, mint = get_cookie(0x4D694E54L) != 0;
	snprintf(t, sizeof(t), "AES %x, ap_count %d, MagX %s, MiNT %s: double clicks counted by %s",
		 (unsigned)aes_version(), aes_count(), magx ? "yes" : "no", mint ? "yes" : "no",
		 aes_count() < 0 || magx || mint ? "the AES" : "EFTP");
	conn_log("EFTP", " -- ", t, (long)strlen(t));
	snprintf(t, sizeof(t), "scrolling drawn off the screen: %s", offpage_state());
	conn_log("EFTP", " -- ", t, (long)strlen(t));
}

/* the Hebrew keyboard switched (common's hebkey.c, F10, which has no
   menu entry; decided 7 Nov 2026): the badge at the right end of the
   toolbar, drawn or gone (the guidelines, 5.3) */
static void hebrew_changed(void)
{
	main_badge_later(!hebrew_kbd);
}

/* a notification's Show (only one is sent: the transfers done) */
static void notify_show(short id, short button)
{
	(void)id;
#ifdef AES_PROFILE
	nf_debug(button == 1 ? "NOTIFY Show\n" : "NOTIFY other\n");
#endif
	if (button == 1)
		win_show();
}

/* ---------------- staying alive during a transfer ----------------
 * A transfer runs in one go, but the screen stays alive: pf_idle (while
 * waiting for the network) and every progress update come here, where
 * windows are redrawn, and Esc, Undo or the Stop button stop it. */
static unsigned long esc_quiet_until;	/* keys_flush(); 0: none */

/* An event is handled whole before the next is taken: what it does
   (files added, rows removed) redraws the queue, which polls while a run
   goes, and an event handled in there went one level deeper each time.
   Ctrl+T held while a run went (the key repeating, each repeat putting the
   waiting files at its end again) took the 24 KB stack past its end, over
   the AES's parameter block, and TOS ended EFTP with "Illegal AES function
   call", on an ST and a Falcon alike (2.19 to 2.22). in_event says one
   is being handled: ui_poll then returns, and idle() only waits. A run
   started from an event (queue_run) sets it to 0 while it goes, so its
   window works and Stop stops it, as before */
short in_event;

static void handle_event(short which, short *msg, AEVENT *ev);

static void handle_poll_event(short which, short *msg, AEVENT *ev)
{
	in_event++;
	handle_event(which, msg, ev);
	in_event--;
}

static void handle_event(short which, short *msg, AEVENT *ev)
{
	if ((which & MU_MESAG) && notify_message(msg))
		which &= ~MU_MESAG;	/* BGEM.NG's */
	if (which & MU_MESAG) {
		switch (msg[0]) {
		case WM_REDRAW:
		case WM_TOPPED:
		case WM_NEWTOP:
		case WM_MOVED:
		case WM_SIZED:
		case WM_FULLED:
		case WM_ICONIFY:
		case WM_UNICONIFY:
		case WM_ALLICONIFY:
		case WM_ARROWED:	/* the view, while it runs (decided 29 Nov 2026) */
		case WM_VSLID:
		case WM_HSLID:
			win_message(msg);
			break;
		case MN_SELECTED:	/* command() takes only what adds to the run */
			command(mbar_command(&mb, msg[4]));
			menu_tnormal(mb.tree, msg[3], 1);
			break;
		case AP_TERM:
			conn_stop = 1;
			quit = 1;
			break;
		default: {
			/* a drop now is refused, not left unanswered */
			DROP d;
			dd_message(msg, 0, &d);
			dd_done(&d);
		}
		}
	}
	if (which & MU_KEYBD) {
		short scan = KEY_SCAN(ev->kreturn);
		if (scan == 0x01 || scan == 0x61) {	/* Esc, Undo */
			if (!esc_quiet_until || (long)(pf_ms() - esc_quiet_until) >= 0)
				conn_stop = 1;
		} else if (!main_iconified) {
			/* the panes' keys and the shortcuts: what only moves the
			   view, or puts files in the run, works; the rest waits */
			WIN *top = win_focused();
			if (!shortcut(ev->kstate, ev->kreturn) && top && top->key)
				top->key(top, ev->kstate, ev->kreturn);
			menu_update();
		}
	}
	if (which & MU_BUTTON) {
		if (toolbar_stop_hit(ev->mx, ev->my))
			conn_stop = 1;
		else if (!main_iconified) {
			/* the panes and their bars, the toolbar's Upload and
			   Download: selecting, scrolling, adding to the run */
			if (win_mouse(ev->mx, ev->my, ev->mbutton, 1, ev->kstate))
				menu_update();
			wait_release();
		}
	}
}

/* after a stop: the keys still waiting go, and for a second Esc and
   Undo stop nothing. An Esc pressed twice, or repeating while it was
   held, would otherwise stop what comes next too (reading the folders
   again) */
void keys_flush(void)
{
	short msg[8], n = 0;
	AEVENT ev;
	while (n++ < 32 && (evnt_multi_(MU_KEYBD | MU_TIMER, 1, 1, 1, 0, msg, &ev) & MU_KEYBD))
		;
	esc_quiet_until = pf_ms() + 1000;
}

void ui_poll(void)
{
	short msg[8], which, wait = 0, n = 0, mb, mx, my;
	AEVENT ev;
	/* TOS 1.04's AES, asked with no wait, gives the timer and keeps a key
	   or a press for a later call: on an ST during a download, keys came
	   seconds late or were lost. An AES before 2.0 is therefore always
	   asked with 1 ms, which lets it hand them over (an ST's network, a
	   serial line, is the slower part, so the tick costs it nothing); a
	   later one only with a key in the BIOS's buffer or a button down, as
	   on a Falcon a turn that waits slowed a fast network (19 Oct 2026).
	   Decided 29 Nov 2026: the window works while a transfer runs */
	if (in_event) {
		/* the AES's turn all the same (the machine isn't held longer:
		   a listing read inside an event, 50 ms more on a Falcon),
		   the events kept for when this one is done */
		evnt_multi_(MU_TIMER, 1, 1, 1, 0, msg, &ev);
		return;
	}
	vq_mouse(vdi_h, &mb, &mx, &my);
	if (aes_version() < 0x0200 || Bconstat(2) || (mb & 3))
		wait = 1;
	/* and all that waits, not one a turn: on an ST a turn comes a few
	   times a second, and keys typed meanwhile (Down, Down, Tab) queued
	   up for seconds */
	do {
		which = evnt_multi_(MU_MESAG | MU_KEYBD | MU_BUTTON | MU_TIMER, 1, 1, 1, wait, msg, &ev);
		if (which & ~MU_TIMER)
			handle_poll_event(which, msg, &ev);
	} while ((which & ~MU_TIMER) && ++n < 16);
}

/* waiting for the network. While data moves (some came or went in the
   last half second) EFTP looks again at once and gives GEM a turn every
   50 ms: a turn with a pause lasts a tick or more, several times the
   gap between segments on a fast network, so a small STinG window
   filled and the server had to wait (19 Oct 2026). When nothing
   moves, the short pause as before, so a long wait for the server
   leaves the CPU to the others under a multitasking AES */
static long idle_seen = -1, idle_turns;
static unsigned long moved_at, gem_at, moved_since, gem_ms;

/* for the log, once data stops moving: how long GEM had meanwhile */
void idle_report(void)
{
	if (moved_since && moved_at - moved_since >= 2000) {
		char note[100];
		snprintf(note, sizeof(note), "data moved for %lu ms; GEM had %ld turns, %lu ms of it",
			 moved_at - moved_since, idle_turns, gem_ms);
		conn_log("EFTP", " -- ", note, (long)strlen(note));
	}
	moved_since = 0;
}

static void idle(void)
{
	short msg[8], which;
	AEVENT ev;
	unsigned long now = pf_ms();
	long bytes = conn_bytes + conn_bytes_out;
	if (bytes != idle_seen) {
		if (!moved_since || now - moved_at >= 500) {
			idle_report();
			moved_since = now;
			idle_turns = 0;
			gem_ms = 0;
		}
		idle_seen = bytes;
		moved_at = now;
	}
	if (now - moved_at < 500) {
		if (now - gem_at < 50) {
			/* not again before the clock's next step (5 ms): STinG
			   does its work in an interrupt, and a program always
			   inside it could hold that up */
			while (pf_ms() == now)
				;
			return;
		}
		ui_poll();
		gem_at = pf_ms();
		idle_turns++;
		gem_ms += gem_at - now;
		return;
	}
	idle_report();
	if (in_event) {
		evnt_multi_(MU_TIMER, 1, 1, 1, 5, msg, &ev);
		return;
	}
	which = evnt_multi_(MU_MESAG | MU_KEYBD | MU_BUTTON | MU_TIMER, 1, 1, 1, 5, msg, &ev);
	if (which & ~MU_TIMER)
		handle_poll_event(which, msg, &ev);
}

/* a password that can't be encrypted goes into EFTP.INF as it is, and the
   user is told, once (the AERA guidelines, 7.2) */
static void warn_plain(const char *keyfile)
{
	alert(1, "[1][EFTP can't write its key file, %s, so the passwords in EFTP.INF are kept unencrypted. "
		 "Is the disk locked or full?][ OK ]", keyfile);
}

/* ---------------- connecting ---------------- */

/* the way to a site: plain FTP straight to it; FTPS straight to it with
   TLS on the Atari in a Direct connection; else FTPS and SFTP through the Gateway
   gateway, which is told the server in the login
   ("sftp:user@host:port") */
static FTP *open_site(SITE *s, char *err, int errlen)
{
	const char *user = s->anon ? "anonymous" : s->user;
	const char *pass = s->anon ? "" : s->pass;
	if (site_via_gateway(s)) {
		char login[200];
		snprintf(login, sizeof(login), "%s:%s@%s:%u", s->proto == PR_SFTP ? "sftp" :
			 s->proto == PR_FTPSI ? "ftps-implicit" : "ftps", user, s->host, site_port(s));
		return ftp_open(opt.gate, opt.gateport, login, pass, FTP_PLAIN, err, errlen);
	}
	return ftp_open(s->host, site_port(s), user, pass, s->proto == PR_FTPS ? FTP_EXPLICIT :
			s->proto == PR_FTPSI ? FTP_IMPLICIT : FTP_PLAIN, err, errlen);
}


int connect_site(SITE *s)
{
	char err[200], m[120];
	FTP *f;
	if (ftp)
		disconnect();
	if (!s->host[0]) {
		alert(1, "[1][This site has no server name.][ OK ]");
		return 0;
	}
	if (!strcmp(net_stack(), "none")) {
		alert(1, "[3][No network: EFTP needs STinG|(or MiNTnet) to be loaded.][ OK ]");
		return 0;
	}
	if (site_via_gateway(s) && !opt.gate[0]) {
		if (s->proto == PR_SFTP || get_cookie(0x5F435055L) < 20)	/* _CPU: no Direct connection */
			alert(1, "[1][%s needs the Gateway:|on the Gateway, aera-gateway|install ftp; then type its|address in Settings > Gateway.][ OK ]",
			      proto_name(s->proto));
		else
			alert(1, "[1][FTPS needs a Direct connection|(Options menu, on a TT or Falcon)|or the Gateway|(Settings > Gateway).][ OK ]");
		return 0;
	}
	if (site_via_gateway(s))
		snprintf(m, sizeof(m), "Connecting to %s through %s...   (Esc stops)", s->host, opt.gate);
	else
		snprintf(m, sizeof(m), "Connecting to %s...   (Esc stops)", s->host);
	status(m);
	if (pf_clock()[0])		/* a 200 Hz clock that isn't (atari/plat_tos.c) */
		conn_log("EFTP", " -- ", pf_clock(), (long)strlen(pf_clock()));
	busy(1);
	conn_stop = 0;
	ftp_timeout = opt.timeout;
	f = open_site(s, err, sizeof(err));
	busy(0);
	if (!f) {
		status("");
		if (!conn_stop)
			alert(1, "[1][Can't connect to %s:|%s][ OK ]", s->host, err);
		conn_stop = 0;
		return 0;
	}
	ftp = f;
	/* a copy: the site list may change while connected */
	if (s != &conn_site)
		conn_site = *s;
	cur_site = &conn_site;
	/* the server's own name (not the gateway's), and how it is secured */
	if (site_via_gateway(s))
		snprintf(m, sizeof(m), "Connected to %s through the Gateway  -  %s", s->host, proto_name(s->proto));
	else if (ftp_security(f)[0])
		snprintf(m, sizeof(m), "Connected to %s  -  %s", s->host, ftp_security(f));
	else
		snprintf(m, sizeof(m), "Connected to %s%s%s", f->host, f->system[0] ? "  -  " : "", f->system);
	/* where the site says to start, on both sides */
	if (s->rdir[0] && !ftp_cd(ftp, s->rdir) && check_line())
		alert(1, "[1][The folder %s isn't there:|%s][ OK ]", s->rdir, ftp->err);
	if (s->ldir[0] && pf_isdir(s->ldir))
		local_cd(s->ldir);
	if (!remote_load_saying(m))
		status(m);
	toolbar_redraw();
	menu_update();
	return 1;
}

void disconnect(void)
{
	if (!ftp)
		return;
	busy(1);
	status("Closing the connection...");
	ftp_close(ftp);
	ftp = 0;
	busy(0);
	status("");
	files_disconnected();
	toolbar_redraw();
	menu_update();
}

/* the same server again, in the folder it showed: after the server
   hung up (servers do, after a few quiet minutes) */
int reconnect(void)
{
	char back[256], err[200], m[120];
	SITE s = conn_site;
	FTP *f;
	str_copy(back, ftp ? ftp->cwd : "", sizeof(back));
	if (ftp) {
		ftp_close(ftp);
		ftp = 0;
	}
	snprintf(m, sizeof(m), "Connecting to %s again...   (Esc stops)", s.host);
	status(m);
	busy(1);
	f = open_site(&s, err, sizeof(err));
	busy(0);
	if (!f) {
		status("");
		files_disconnected();
		toolbar_redraw();
		menu_update();
		if (!conn_stop)
			alert(1, "[1][Can't connect to %s again:|%s][ OK ]", s.host, err);
		return 0;
	}
	ftp = f;
	if (back[0])
		ftp_cd(ftp, back);
	snprintf(m, sizeof(m), "Connected to %s again", s.host);
	status(m);
	toolbar_redraw();
	menu_update();
	return 1;
}

/* is the line still there? if the server went, say so once, and offer to
   connect again */
int check_line(void)
{
	char back[256];
	if (!ftp)
		return 0;
	if (ftp_alive(ftp))
		return 1;
	str_copy(back, ftp->cwd, sizeof(back));
	status("The server closed the connection.");
	if (alert(1, "[1][The server closed the|connection.][Reconnect|Cancel]") == 1 && reconnect()) {
		remote_load();
		status("Connected again: try that once more.");
		return 0;		/* what was asked for: again, by hand */
	}
	if (ftp) {
		ftp_close(ftp);
		ftp = 0;
	}
	files_disconnected();
	toolbar_redraw();
	menu_update();
	return 0;
}

/* keep the line open while the user looks at things: servers hang up on
   a quiet line after a few minutes */
static void keep_alive(void)
{
	if (!ftp || running || !opt.keepalive)
		return;
	if (ftp->used && pf_ms() - ftp->used < (unsigned long)opt.keepalive * 1000UL)
		return;
	if (!ftp_noop(ftp) && !ftp_alive(ftp)) {
		ftp_close(ftp);
		ftp = 0;
		files_disconnected();
		toolbar_redraw();
		menu_update();
		status("The server closed the connection (Connect opens it again).");
	}
}

/* ---------------- commands ---------------- */

static void do_quit(void)
{
	if (running)
		return;
	if (xfer_count(XS_WAIT) &&
	    alert(2, "[2][Some files are still waiting|to be transferred. Quit anyway?][Quit|Cancel]") != 1)
		return;
	quit = 1;
}

void main_closed(void);
void main_closed(void)
{
	do_quit();
}

/* while a run goes (D19; decided 29 Nov 2026): what puts files at its
   end, and what only changes the view */
static int during_run(short cmd)
{
	return cmd == C_TRANSFER || cmd == C_UPLOAD || cmd == C_DOWNLOAD || cmd == C_SELALL || cmd == C_LOG;
}

static void command(short cmd)
{
	int side = focus_side();
	if (running && !during_run(cmd))
		return;
	switch (cmd) {
	case C_ABOUT: dlg_about(); break;
	case C_SITES: {
		SITE *s = dlg_sites();
		if (s)
			connect_site(s);
		break;
	}
	case C_QUICK: {
		SITE *s = dlg_quick();
		if (s) {
			quick = *s;
			connect_site(&quick);
		}
		break;
	}
	case C_DISCONNECT: disconnect(); break;
	case C_QUIT: do_quit(); break;
	case C_TRANSFER: files_transfer(side); break;
	case C_NEWFOLDER: files_new_folder(side); break;
	case C_RENAME: files_rename(side); break;
	case C_DELETE: files_delete(side); break;
	case C_CHMOD: files_chmod(); break;
	case C_UPLOAD: files_transfer(SIDE_LOCAL); break;
	case C_DOWNLOAD: files_transfer(SIDE_REMOTE); break;
	case C_DLLIB: library_download(); break;
	case C_LNEWFOLDER: files_new_folder(SIDE_LOCAL); break;
	case C_RNEWFOLDER: files_new_folder(SIDE_REMOTE); break;
	case C_LRENAME: files_rename(SIDE_LOCAL); break;
	case C_RRENAME: files_rename(SIDE_REMOTE); break;
	case C_LDELETE: files_delete(SIDE_LOCAL); break;
	case C_RDELETE: files_delete(SIDE_REMOTE); break;
	case C_LREFRESH: files_refresh(SIDE_LOCAL); break;
	case C_RREFRESH:
		if (ftp)
			files_refresh(SIDE_REMOTE);
		break;
	case C_HELP: help_key_pressed(); break;
	case C_KEYS: dlg_shortcuts(); break;
	case C_SELALL:		/* the pane with the keyboard: the transfers too */
		if (win_focused() == &w_queue)
			queue_select_all();
		else
			files_select_all(side);
		break;
	case C_COPY:
		if (side_of(win_focused()) >= 0)
			files_copy(side_of(win_focused()));
		break;
	case C_REFRESH:
		files_refresh(SIDE_LOCAL);
		if (ftp)
			files_refresh(SIDE_REMOTE);
		break;
	case C_HIDDEN:
		opt.hidden = !opt.hidden;
		store_save_settings();
		files_refresh(SIDE_LOCAL);
		if (ftp)
			files_refresh(SIDE_REMOTE);
		break;
	case C_RETRY:
		xfer_retry();
		queue_run();
		break;
	case C_CLEARDONE: xfer_clear_done(); break;
	case C_CLEARALL:
		if (xfer_count(XS_WAIT) && alert(2, "[2][Take the waiting files off|the list too?][Clear|Cancel]") != 1)
			break;
		xfer_clear_all();
		break;
	case C_LOG: queue_show_log(!show_log); break;
	case C_SETTINGS:
		if (dlg_settings()) {
			set_logging();
			ftp_timeout = opt.timeout;
			store_save_settings();
			colours_init();
			files_refresh(SIDE_LOCAL);
			if (ftp)
				files_refresh(SIDE_REMOTE);
			win_redraw_all();
		}
		break;
	case C_FONT: font_menu(); break;
	case C_FALCON:
		if (falcon_mode_set(!opt.falcon))
			store_save_settings();
		break;
	case C_PLOG:
		opt.log = !opt.log;
		set_logging();
		store_save_settings();
		break;
	}
	menu_update();
	/* the same for the case: command 14 bytes longer (branched over, never run) */
	__asm__ volatile("bra.w 1f\n\t.space 226\n1:");
}

void ui_command(short cmd)
{
	command(cmd);
}

/* ---------------- events ---------------- */

#ifdef AES_PROFILE
/* the speed rig's F9: what v_gtext costs this machine's VDI under each
   clip, to Hatari's console. A clip's edges from the text's (on a byte,
   33 letters wide, a cell high): left, right, top, bottom; 99 none, 98
   the whole screen */
static void text_bench(void)
{
	static const char t[] = "DOC167.TXT          3 KB 26.10.26";
	static const short edge[][4] = { { 99, 0, 0, 0 }, { 98, 0, 0, 0 }, { 0, 0, 0, 0 },
		{ 0, 2, 0, 2 }, { -8, 8, -4, 1 }, { -8, 1, -4, 4 }, { -8, 2, -4, 2 }, { -2, 0, -2, 0 } };
	short k, i, clip[4], x0 = 8 * cw, x1 = x0 + 33 * cw;
	char b[100];
	wind_update(BEG_UPDATE);
	graf_mouse(M_OFF, 0);
	vswr_mode(vdi_h, 2);
	vst_color(vdi_h, 1);
	for (k = 0; k < (short)(sizeof(edge) / sizeof(edge[0])); k++) {
		u32 t0;
		short y = 3 * ch + k * (ch + 10);
		clip[0] = edge[k][0] >= 98 ? 0 : x0 + edge[k][0];
		clip[1] = edge[k][0] >= 98 ? 0 : y + edge[k][2];
		clip[2] = edge[k][0] >= 98 ? scr_w - 1 : x1 + edge[k][1] - 1;
		clip[3] = edge[k][0] >= 98 ? scr_h - 1 : y + ch + edge[k][3] - 1;
		vs_clip(vdi_h, edge[k][0] != 99, clip);
		t0 = tos_ms();
		for (i = 0; i < 40; i++)
			v_gtext_n(vdi_h, x0, y, t, sizeof(t) - 1);
		snprintf(b, sizeof(b), "TEXTBENCH clip %d %d %d %d: %lu us a call of %d letters\n",
			 edge[k][0], edge[k][1], edge[k][2], edge[k][3],
			 (unsigned long)(tos_ms() - t0) * 25, (int)sizeof(t) - 1);
		nf_debug(b);
	}
	vs_clip(vdi_h, 0, clip);
	graf_mouse(M_ON, 0);
	wind_update(END_UPDATE);
	win_redraw_all();
}
#endif

static int shortcut(short kstate, short key)
{
	short scan = KEY_SCAN(key);
	WIN *top = win_focused();
	if (scan == 0x44) {		/* F10 */
		set_hebrew_kbd(!hebrew_kbd);
		return 1;
	}
	if (crash_test(scan))		/* test builds only: F1-F5 crash on purpose */
		return 1;
#ifdef AES_PROFILE
	if (scan == 0x43) {		/* F9 */
		text_bench();
		return 1;
	}
	if (scan == 0x42) {		/* F8: the notification transfers send */
		nf_debug(notify_send("Transfers done", "F8: a test", "Show", 1) ? "NOTIFY sent\n" : "NOTIFY none\n");
		return 1;
	}
#endif
	if (scan == 0x62) {		/* Help */
		if (!running)
			help_key_pressed();
		return 1;
	}
	if (scan == 0x01) {		/* Esc: read again, as the desktop does */
		command(C_REFRESH);
		return 1;
	}
	/* key_ctrl: a ^key typed while EFTP was busy comes with kstate 0 */
	if (key_ctrl(kstate, key)) {
		short cmd = C_NONE;
		switch (scan) {
		case 0x25: cmd = C_SITES; break;	/* K */
		case 0x20: cmd = C_DISCONNECT; break;	/* D */
		case 0x10: cmd = C_QUIT; break;		/* Q */
		case 0x16: cmd = C_QUIT; break;		/* U: closes the one window */
		/* ^W, the next window of EFTP's own: with one, nothing (3.1) */
		case 0x14: cmd = C_TRANSFER; break;	/* T */
		case 0x31: cmd = C_NEWFOLDER; break;	/* N */
		case 0x12: cmd = C_RENAME; break;	/* E */
		case 0x17:				/* I: the server's files only */
			cmd = focus_side() == SIDE_REMOTE ? C_CHMOD : C_NONE;
			break;
		case 0x1e: cmd = C_SELALL; break;	/* A */
		case 0x2e: cmd = C_COPY; break;		/* C */
		case 0x13: cmd = C_REFRESH; break;	/* R */
		case 0x26: cmd = C_LOG; break;		/* L */
		case 0x33: cmd = C_SETTINGS; break;	/* , */
		}
		if (cmd != C_NONE) {
			command(cmd);
			return 1;
		}
	}
	/* Tab: the keyboard to the next pane */
	if (scan == 0x0f) {
		win_focus(top == &w_local ? &w_remote : top == &w_remote ? &w_queue : &w_local);
		menu_update();
		return 1;
	}
	/* Delete: the selected files, unless the transfers pane has the keyboard */
	if (scan == 0x53 && top != &w_queue) {
		command(C_DELETE);
		return 1;
	}
	return 0;
}

static void wait_release(void)
{
	short mx, my, mb, ks;
	for (;;) {
		graf_mkstate(&mx, &my, &mb, &ks);
		if (!(mb & 3))
			return;
		evnt_timer_(10);
	}
}


/* EFTP.PRG's own folder, where its files are (the guidelines, 6.1):
   app_dir() reads it from the command the AES started it with, as the
   current folder is the desktop's when another program starts it with
   shel_write on TOS 1.04 and 4.04 */
static void work_dir(char *out, int size)
{
	str_copy(out, app_dir(), size);
	if (out[0] && out[strlen(out) - 1] == '\\')
		out[strlen(out) - 1] = 0;
}

/* ---------------- tooltips ----------------
 * common's tooltip.c (D18): on a toolbar button or a name too long for its
 * column (win_tip), after the pointer rests 700 ms; BubbleGEM where it
 * runs. hover_x/y: the pointer at the last move */
static short hover_x = -1, hover_y = -1;

static int tip_line_rtl(const char *t, short n)
{
	return line_rtl(t, n);
}

static void tip_repaint(const GRECT *r)
{
	GRECT t = *r;
	win_redraw_area(&t);
}

/* one step of quitting in the log (Write a log), on the disk at once */
static void quit_step(const char *what)
{
	conn_log("EFTP", " -- quit: ", what, (long)strlen(what));
}

/* EFTP crashed and CRASH.LOG is written (common/atari/crash.c): say so
   and leave GEM tidy. Only the AES and VDI: the heap may be what went
   wrong */
static void crash_quit(const char *what)
{
	char a[200];
	graf_mouse(ARROW, 0);
	snprintf(a, sizeof(a), "[3][EFTP has crashed|(%s).|What happened is in|CRASH.LOG, in EFTP's folder.][ Quit ]", what);
	form_alert(1, a);
	if (main_h > 0) {
		wind_close(main_h);
		wind_delete(main_h);
	}
	theme_exit();
	menu_bar(mb.tree, 0);
	v_clsvwk(vdi_h);
	appl_exit();
}

/* VA_START (common/ui/av.c), from the desktop or another program:
   nothing brings the window to the front; files and folders go to the
   server folder shown, as if dragged there */
static void av_start(const char *s)
{
	char path[200];
	const char *p = s;
	int added = 0;
	main_open();
	if (!*s)
		return;
	if (!ftp) {
		alert(1, "[1][Connect to a server first,|then send the files again.][ OK ]");
		return;
	}
	if (running) {
		alert(1, "[1][EFTP is busy with transfers:|send the files again when|they are done.][ OK ]");
		return;
	}
	while ((p = av_arg(p, path, sizeof(path))) != 0) {
		if (files_upload_path(path))
			added++;
		else
			alert(1, "[1][Can't send %s:|it isn't there.][ OK ]", path);
	}
	if (added)
		queue_run();
}

int app_main(void)
{
	short work_out[57], msg[8], d;
	char dir[200];
	AEVENT ev;

	{
		extern int mem_unaligned_ok;
		mem_unaligned_ok = get_cookie(0x5F435055L) >= 20;	/* _CPU */
	}
	ap_id = appl_init();
	if (ap_id < 0)
		return 1;
	key_state_init();	/* a Shift or Ctrl typed during the start keeps its state (3.2) */
	notify_init("EFTP    ");	/* BGEM.NG's notifications (4.5) */
	notify_ask();			/* sends nothing until BGEM.NG answers */
	notify_clicked = notify_show;
	vdi_h = graf_handle(&gl_wchar, &gl_hchar, &d, &d);
	cw = gl_wchar;
	ch = gl_hchar;
	{
		/* the workstation: NVDI needs memory for it (more with many
		   fonts), and on a 4 MB Falcon with accessories it may have
		   none. 0 is no workstation: drawing with it brings NVDI's
		   "Invalid handle" alert, so try once more, then say why and
		   go (the guidelines, 2.1; as EMail) */
		short aes_h = vdi_h, tries;
		long st = (long)Mxalloc(-1L, 0), tt = (long)Mxalloc(-1L, 1), free_kb;
		if (st == -32) {		/* TOS 1.x: no Mxalloc, no TT RAM */
			st = (long)Malloc(-1L);
			tt = 0;
		}
		free_kb = ((st > 0 ? st : 0) + (tt > 0 ? tt : 0)) / 1024;
		for (tries = 0; tries < 2; tries++) {
			vdi_h = v_opnvwk_(aes_h, work_out);
			if (vdi_h > 0)
				break;
			evnt_timer_(500);
		}
		if (vdi_h <= 0) {
			char a[200];
			snprintf(a, sizeof(a), "[3][EFTP can't open its screen:|the VDI has no memory for it.|%ld KB were free; the|accessories hold the rest.|Load fewer, or add memory.][ Quit ]",
				 free_kb);
			form_alert(1, a);
			appl_exit();
			return 1;
		}
	}
	scr_w = work_out[0] + 1;
	scr_h = work_out[1] + 1;
	vq_extnd(vdi_h, 1, work_out);
	planes = work_out[4];
	pb_vdi(vdi_h);		/* the pane bars by the VDI and the CPU, where they can be */
	if (!screen_check("EFTP", scr_w)) {	/* not in ST low */
		v_clsvwk(vdi_h);
		appl_exit();
		return 1;
	}
	vst_alignment(vdi_h, 0, 5);
	wind_get(0, WF_WORKXYWH, &desk_x, &desk_y, &desk_w, &desk_h);
	graf_mouse(BUSYBEE, 0);

	work_dir(dir, sizeof(dir));
	crash_install(dir, "EFTP", ftp_version);
	help_init();			/* memory the help viewer may read */
	av_init("EFTP");		/* the desktop's AV server, if there is one */
	crash_cleanup = crash_quit;
	crash_report = conn_log_append;	/* the report in EFTP.LOG too */
	conn_log_size = pf_handle_size;	/* the log's 256 KB cap from the open handle (6.5) */
	secret_warn = warn_plain;	/* before anything is saved */
	pf_init();			/* one look at the directory a file */
	store_init(dir);
	nf_on = opt.natfeats;	/* NatFeats only where the INF asks (6.5), before the first log line */
	dlg_title = "EFTP";		/* dialog windows on MiNT and MagiC (3.5) */
	dlg_redraw_hook = win_redraw_msg;	/* EFTP's window drawn while one is open */
	if (get_cookie(0x5F435055L) < 20)	/* _CPU: a Direct connection needs a 68020 */
		opt.falcon = 0;
	colours_init();
	font_apply();
	/* under EdDI (NVDI) a screen-sized off-screen bitmap for scrolling
	   (win.c's scroll_rows), only when 1 MB stays free beside it for
	   STinG and the transfers (300 KB of a 4 MB Falcon in 256 colours) */
	offpage_init(vdi_h, scr_w, scr_h, planes, 1024L * 1024);
	hebrew_kbd_hook = hebrew_changed;
	set_logging();
	log_aes();
	net_init();
	falcon_dsp_init();
	pf_idle = idle;
	ftp_timeout = opt.timeout;

	files_init();
	queue_init();
	if (mbar_build(&mb, bar, gl_wchar, gl_hchar, scr_w, scr_h)) {
		form_alert(1, "[3][EFTP: not enough memory.][ Quit ]");
		offpage_exit();
		v_clsvwk(vdi_h);
		appl_exit();
		return 1;
	}
	menu_bar(mb.tree, 1);
	graf_mouse(ARROW, 0);

	main_open();
	local_load();
	files_disconnected();
	menu_update();
	if (!strcmp(net_stack(), "none"))
		status("No network: load STinG (or run MiNT) to connect to servers.");
	else
		status("Connect lists your sites; File > Quick connect takes any server.");

	crash_offer("EFTP", "in EFTP's folder");
	if (store_lost_passwords)
		alert(1, "[1][EFTP.KEY is missing or new: type the passwords again in Options > Sites.][ OK ]");
	tip_init(tip_repaint);
	tip_rtl = tip_line_rtl;
	evnt_set_m1(1, 0, 0, 1, 1);

	while (!quit) {
		short which;
		evnt_set_m1(1, hover_x, hover_y, 1, 1);
		/* 0x101/3/0: wake on any button press, left or right, at once:
		   one click asked for (the guidelines' 5.8; asking for two held
		   every press back for the double-click time). A list times its
		   double clicks itself (common's click.c) */
		main_badge_now();	/* the Hebrew keyboard's badge, when asked for */
		which = evnt_multi_(MU_MESAG | MU_KEYBD | MU_BUTTON | MU_TIMER | MU_M1, 0x101, 3, 0, tip_wait(1000), msg, &ev);
		aes_profile_tag((which & MU_MESAG) ? (msg[0] == WM_REDRAW ? "redraw" : msg[0] == MN_SELECTED ?
				"menu" : "message") : (which & MU_KEYBD) ? "key" : (which & MU_BUTTON) ? "click" :
				(which & MU_M1) ? "hover" : "timer");
		if ((which & MU_M1) && !main_iconified) {
			short k;
			graf_mkstate(&hover_x, &hover_y, &k, &k);
			win_hover(hover_x, hover_y);
		}
		tip_tick(which, main_iconified ? -1 : hover_x, hover_y, win_tip);
		if ((which & MU_MESAG) && notify_message(msg))
			which &= ~MU_MESAG;	/* BGEM.NG's */
		if (which & MU_MESAG) {
			const char *va;
			switch (msg[0]) {
			case MN_SELECTED:
				command(mbar_command(&mb, msg[4]));
				menu_tnormal(mb.tree, msg[3], 1);
				break;
			case AP_TERM:
				quit = 1;
				break;
			default: {
				DROP d;
				/* files dropped go up, as VA_START's */
				switch (dd_message(msg, DD_WANT_FILES, &d)) {
				case DD_FILES: av_start(d.data); break;
				case DD_NONE:
					if (av_message(msg, &va) == AV_START)
						av_start(va);
					else
						win_message(msg);
				}
				dd_done(&d);
			}
			}
		}
		if (main_iconified)	/* an icon takes no keys or clicks */
			which &= ~(MU_KEYBD | MU_BUTTON);
		if (which & MU_KEYBD) {
			WIN *top = win_focused();
			if (!shortcut(ev.kstate, ev.kreturn) && top && top->key)
				top->key(top, ev.kstate, ev.kreturn);
			menu_update();
		}
		if (which & MU_BUTTON) {
			short h = wind_find(ev.mx, ev.my), t, dd;
			wind_get(0, WF_TOP, &t, &dd, &dd, &dd);
			if (h > 0 && h != t)	/* a click in a window behind: bring it up too */
				wind_set(h, WF_TOP, 0, 0, 0, 0);
			if (win_mouse(ev.mx, ev.my, ev.mbutton, 1, ev.kstate))
				menu_update();
			wait_release();
		}
		if (which & MU_TIMER) {
			static short about_made;
			keep_alive();
			if (!about_made) {	/* the first timer event: the start is over, EFTP idle */
				about_made = 1;
				about_ready();
			}
		}
	}

	/* the line closed, the settings kept */
	busy(1);
	if (ftp) {
		status("Closing the connection...");
		ftp_close(ftp);
		ftp = 0;
	}
	{
		/* where this machine kept the user waiting longest (the
		   guidelines' Speed): the four longest stretches */
		const char *w = aes_slowest();
		if (*w) {
			char note[200];
			snprintf(note, sizeof(note), "the longest waits: %s", w);
			conn_log("EFTP", " -- ", note, (long)strlen(note));
		}
	}
	conn_log_flush();
	str_copy(opt.ldir, ldir, sizeof(opt.ldir));
	/* each step of the way out in the log, written at once: if the
	   machine bombs after the window has gone (seen 10 Nov 2026), the
	   last line says where */
	main_close();
	quit_step("the window closed");
	store_save_settings();
	quit_step("settings saved");
	theme_exit();			/* the palette back as it was */
	offpage_exit();
	menu_bar(mb.tree, 0);
	av_exit();
	v_clsvwk(vdi_h);
	quit_step("colours, menu bar and VDI given back");
	crash_remove();
	{
		const char *o = crash_over();
		char t[220];
		snprintf(t, sizeof(t), "crash catcher off%s%s", *o ? "; hooked over it: " : "", o);
		quit_step(t);
	}
	appl_exit();
	quit_step("out of the AES");
	return 0;
}

/* common's atari/cpucheck.c (cpucheck_cf.S in the FireBee build) is the
   program's main(), and calls app_main(). A release has two packages with
   the same names in them (decided 22 Nov 2026; the guidelines, 7.4): the
   standard one's EFTP.PRG runs on every 68000 and 68030 machine, and on a
   FireBee (_CF_ in the jar) says to install the FireBee package and goes;
   the FireBee package's, ColdFire code, says the opposite anywhere else */
const long cpu_need = 0;
#ifdef __mcoldfire__
const char cpu_alert[] = "[3][EFTP.PRG is for the FireBee.|On an ST, a TT or a Falcon,|install EFTP's standard|package.][ Quit ]";
#else
const char cpu_alert[] = "";
const char cpu_cf_alert[] = "[3][EFTP.PRG is for the ST, TT and|Falcon. On the FireBee,|install EFTP's FireBee|package.][ Quit ]";
#endif
