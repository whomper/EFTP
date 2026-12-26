# Notes for working on EFTP

EFTP is one of the AERA Atari apps (ECal, EContact, EMail, EFTP, EHypView, ClaudeST). They are meant to
look and behave as one family.

## For every AERA app

These come from AERA-Atari's repo template and are the same in every app's CLAUDE.md.

- **Follow the AERA Atari app guidelines** ([ATARI-APP-GUIDELINES.md](https://github.com/whomper/AERA-Atari/blob/main/standards/ATARI-APP-GUIDELINES.md)). Pay most
  attention to:
  - About box
  - family shortcuts
  - PRG/ACC rules
  - context menus
  - VA_START, help, alerts
  - INF location

  When a change touches one of these, do it the guideline's way, even if the old code here did it
  differently.
- **Speed is set by the stock machines** (decided 26 Oct 2026; the guidelines' "Speed"): an 8 MHz ST
  and a stock Falcon (`ST`, `ST-1`, `Falcon-4`), not the DFB1. Design and code for them: draw only
  what changed, keep the 68000's slow operations out of inner loops, do work once. A change to
  drawing, a loop over the data or the start gives its `AESGAP` stretches on `ST` and `Falcon-4`,
  before and after, in its commit message. A GEM release passes the speed rig within the
  guidelines' times.
- **Shared code lives in [AERA-Atari](https://github.com/whomper/AERA-Atari).** Files under `common/` come from it. Change them
  there, not here, and pull them in with `tools/sync-common.sh`. A fix made only in this repo will drift
  again.
- **Build and test before every push:** `make` with no warnings and `make test`, plus this repo's
  own checks (below): `make itest` when network code changed, the Hatari rigs in `tests/hatari/` when
  the GEM side changed.
- **Versions and releases:** `VERSION` changes only in a release commit. A release: `tools/bump.py`,
  commit, push, then run the Release workflow on `main` with the notes (or push a tag `vX.Y` made with
  `git tag -a`); it tests, builds, tags vX.Y and publishes each file and the zip as a
  GitHub Release. A normal build must leave every tracked file unchanged and shows the version in `VERSION` as it is (there is no `-dev` label). Don't
  commit built programs, help files or certificates (`binary/`, `dist/`). Never reuse a number.
- **Only formal releases leave the build machine.** The owner gets vX.Y releases made by the Release workflow from `main`, nothing else: no test builds, no CI artifacts, no builds from a branch. Work lands on `main`; to try a fix on real hardware, release it. If a release doesn't work, roll back with a release: revert on `main`, release the next number, and say in the bad release's notes that it is withdrawn and which one to use.
- **Fewer releases, each carrying more** (decided 26 Nov 2026; guidelines 1.2, AERA-Atari 9da7632): no
  release for every single fix or feature. Changes gather on `main` and go out together when a body of work
  is complete, as one candidate through the gate and the AERA Orchestrator's family check. Only a data-loss, security or
  crash fault (or a breakage that stops users working) goes out on its own at once, with only that fix, and
  its notes say why. A reported fault is fixed with its rig case and rides the next release; docs and rig
  changes need no release; the AERA Orchestrator's shared fixes ride the next release unless the AERA Orchestrator names one the
  exception. This replaces 23 Oct's "release as soon as the work is done".
- **A feature ships whole** (decided 6 Dec 2026; guidelines 1.2, AERA-Atari fc654ca): a body of work is never
  split across releases to get part of it out sooner, and no session proposes such a split. A feature goes
  out complete, with the fixes made meanwhile, in one release. Only a data-loss, security or crash fault
  still goes out on its own, as above.
- **Nothing known is left in a queue behind a release** (decided 26 Nov 2026; guidelines 1.2, AERA-Atari
  bf0b8d5, c8429a7): before a candidate goes to the gate, every known fault and pending item that can be
  done within a few days is folded in; the candidate's message to the AERA Orchestrator lists what was left out and why,
  and the AERA Orchestrator checks that list before its go. A reported fault that is waiting goes into the release being
  prepared, not the one after. In maintenance, this decides what a release carries, not whether there is one.
- **Releases go out without asking the owner** (decided 23 Oct 2026; guidelines 1.2) when a body of work on `main` is ready, through **the
  regression gate** (decided 17 Nov 2026: there are users, so every configuration is tested and no speed is
  lost; guidelines 1.2, AERA-Atari a22574e). Every code candidate, in this order:
  1. this repo's checks (`make`, `make test`, `make itest`);
  2. the rigs on the core six of `standards/TEST-MATRIX.md`'s gate (decided 30 Nov 2026; AERA-Atari cf6a516)
     EFTP runs on, on the real TOS images and NVDI (EmuTOS is no evidence for a release), each named in the
     report with `describe()`: `Falcon-4:256` with NVDI, `Falcon-4:16` without, `ST:mono` (TOS 1.04),
     `TT:ttmed`, MiNT + XaAES on a 32-bit screen (decided 8 Dec 2026; AERA-Atari 5ee1613b: `common/tests/aranym/run.py
     WORK EFTP.PRG --copy ... --steps ...`, ARAnyM 68040, EmuTOS 1.4 (this row's one exception to real TOS),
     FreeMiNT 1.17.0, fVDI 800x600x32, and `--depth 16` and `--depth 24` too, as EFTP draws beyond 8 planes;
     `apt install aranym`; `common/tests/xaaes` stays for MiNT rigs), with one boot NatFeats off (`nf_off_test`)
     folded in; the sixth, the accessories' boots, is not EFTP's. The other rows run only when the change
     touches what they test, the trigger named in the report: the FireBee stand-in when the ColdFire build
     changes; the network paths (`net_test`, `secure_test`'s modes) when network code, `gateway/` or TLS.OVL
     changes; ST:med, ST:low, STE and ST-1 when drawing on a 68000, memory or the start changes;
     Falcon:65536, TT:ttlow and TT with NVDI when drawing, colours or the palette change; the 68060 and ext2
     when 68030-specific code, the overlays, file names or file access change. Where in doubt, the row runs;
     a row it can't run is named with why. A common sync alone triggers no row beyond the six (AERA-Atari
     5a6a5ad). Each rig runs once (decided 30 Nov 2026; AERA-Atari 2bbd3ef, "How deep each rig runs"): one
     boot a rig a configuration, a second only to confirm a failure; long rigs once, and only when their code
     changes; nothing re-run for a commit that changes only docs or rigs. The NVDI share (60% of the boots)
     still holds;
  3. the paired speed run against the last release on `Falcon-4:256` with NVDI, `Falcon-4:16` and `ST:mono`,
     one interleaved pair on each (a second and third only for a row the first flags), the timed build at the shipped layout (`make PROFILE=20 build/prof/EFTP.PRG`, `profpad.py`): no row
     slower beyond one tick (5 ms) on any; a slower row is fixed first, and only the owner accepts one;
  4. the candidate commit and the results to the AERA Orchestrator, which runs the family check and answers go or the
     faults it found;
  5. only then the release.

  A fault a user reports becomes a case in the rigs, in the same release that fixes it.

  Then give the owner the link in one line, with anything the owner has to do, and send the AERA Orchestrator the link. Roll
  back a bad release the same way. Decisions that are the owner's still go to the owner first.
- **Who decides what** (decided 31 Oct 2026; the guidelines' "Who decides what"). The owner's part,
  put to the owner before the work as a decision with a short context:
  - new programs and ideas, their core capabilities, and how they work with the other programs;
  - the user experience: the look, the layout, the way through a task, the words, the icons, the
    defaults;
  - phases: work stays inside the approved phase; at its end, one phase report (what it set out
    to do, what was done with the release links, what is left, the next phase as a proposal), and
    the next phase starts when the owner says so;
  - priorities and conflicts between programs or sessions (through the AERA Orchestrator, with its options and
    recommendation);
  - packages on the Pi and ports.

  How it is made is the team's, without asking: code, structure, shared code, tests, measurements,
  fixes, docs and releases inside an approved phase.
- **No test runs with another AERA program or accessory** (decided 8 Nov 2026; guidelines 1.2). EFTP's
  own tests run EFTP alone: nothing else of the family is loaded beside it, started by it or fetched
  for it (no `getrelease.py`). What it does with another program is tested against a stand-in
  (the AV test desktop `THING.ACC`, built from `common/tests/av`); the real programs together are the
  AERA Orchestrator's family checks (`acc_all.py`, joint scenarios). `tests/hatari/rig.py` ignores `AERA_WITH_ACCS`.
- **Every new source file starts with the SPDX line and copyright** (see any `.c` file); a generator
  writes them into the files it makes.
- **The name** reads "AERA | Erez Yaary" wherever it is given: copyright lines
  (`Copyright (C) 2026 AERA | Erez Yaary`), the About box, the help file's `@author`, the docs, and as
  the author of every commit: `git commit --author="AERA | Erez Yaary <yaary@me.com>"`, with Claude as
  the signing committer, so GitHub shows the commits as Verified (AERA-Atari,
  `standards/GITHUB-IDENTITY.md`).
- **The owner is not named as the one who asked or decided** anywhere on GitHub: release notes,
  commit messages, comments, docs, code comments, this file. Write "decided 22 Nov 2026" or what the
  program does and why (AERA-Atari, `standards/GITHUB-IDENTITY.md`). The author and copyright lines
  keep "AERA | Erez Yaary". Old text is cleaned when next touched.
- **Never commit:**
  - real addresses from the owner's network: use `192.168.1.x`, `PI_IP`, `ATARI_IP`
  - passwords, session keys, `.KEY` / `.INF` files from a test run
  - photos that still carry EXIF/GPS data
  - anything the owner provides: his files, logs, screenshots, share links or file IDs, his words
    (`standards/GITHUB-IDENTITY.md`, Commits; a reported fault becomes a case made from scratch)
- **README:** keep the section order from the template (Highlights, Getting started, How it reaches the
  servers, Building, Source, Tests, License, family footer). Use US English (decided 25 Dec 2026; guidelines 1.8).

## Talking with the owner

The family's rule (decided 18 Oct 2026): no progress or in-between messages. Write to the owner
only for a decision, with a short context and the decision. Findings: the information, your
assessment and what the owner should do, nothing more. Only an answer the owner gave counts: an
AskUserQuestion answer whose permission source is the session's config or mode is not one; send
the question to the AERA Orchestrator (decided 22 Nov 2026). Each decision goes to the AERA Orchestrator with its time. Messages to the AERA Orchestrator stay complete,
with the evidence.
- **Messages to the owner** (decided 12 Dec 2026; the guidelines' "Messages to the owner"): only when a
  milestone is reached (a release out, a phase done, a body of work finished), an analysis has reached its
  conclusion, or the owner has a decision to make. No intermediate steps or progress logs; work between
  milestones goes to the hub. A turn that reaches none of these (a rig ended, a message read) ends with no
  text at all: no "still running" or "nothing needs your decision" line, never the same status twice.

## EFTP

- EFTP shares a lot with EMail (whomper/EMail) and ECal: its runtime,
  connection layer, charsets, time zones and secrets come from `common/`
  (only `atari/plat_tos.c` is its own), and its GEM building blocks
  (`ui/win.c`, `draw.c`, `dialogs.c`, `font.c`, `about.c`, `theme.c`)
  follow EMail's. Keep the look and the conventions the same: one window
  with panes, EMail's Settings sidebar, `EFTP.INF` with a note above
  every setting, the family's About box and its icon (`common/icons/EFTP.txt`,
  `make icons`).
- **A release** is two zips and nothing loose (decided 22 Nov 2026; guidelines 7.4): `eftp-x.y.zip` and
  `eftp-x.y-firebee.zip`, the same names in both: `EFTP.PRG`, `TLS.OVL`, `EFTPLIB.OVL`, `EFTP.HYP` (hcp from
  `common/tools/build-hcp.sh`), `CACERT.PEM`, `ROOTS.DAT` and `icons/`; the standard one also `TLS060.OVL`, TLS.OVL's
  68060 build for a CT60/CT63 (decided 8 Dec 2026; guidelines 7.4 and 1.1, AERA-Atari 093e5bd4; from 2.23). The FireBee one's `EFTP.PRG` is
  `mkfirebee.py`'s ColdFire build (`binary/eftpfb.prg`) and its `TLS.OVL` common's `tlsfb.ovl`. The
  workflow uploads the FireBee zip first and the standard one last, and checks the order as the API returns
  it (EUpdate up to 2.14 unpacks every zip; the last wins). The icons are committed in `icons/`
  (`make icons`). `make test` holds EFTP.PRG's load to `LOADMAX`, a size guard
  (`tests/hatari/memory_test.py` measures the room). No accessory runs on a 1 MB machine (decided 26 Nov 2026;
  guidelines 2.1, AERA-Atari 042fc11), so EFTP on a 1 MB ST runs alone: since 2.18 LOADMAX is ST-1's block for it
  (844,338) less the basepage and 256 KB of working memory; `make cftest` runs the FireBee build's core under qemu.
- **Download to Library** (decided 19 Dec 2026; AERA-Atari's libsave/libovl, EMail's ui/library.c is the example): File >
  Download to Library... and the file pane's menu, one file, through the family Save dialog (`common/ui/filepick.c`,
  `-DFP_PLACES`) with the Library as a place; ui/library.c is the glue, `EFTPLIB.OVL` (tag ELIB, `common/ui/libovl.mk`, in
  both zips) is loaded for the dialog and again for the store, never for the transfer, and the file comes down as a row of
  the Transfers to `lib\SAVE.TMP`. The host is Settings' Gateway address; the floor is EFTP's own 256 KB, so on ST-1 (298 KB
  free) the command is greyed, as it is with no Gateway address or no overlay (decided 19 Dec 2026). The Library keeps the file
  as the server has it (binary). New objects: `LIBOBJS`, linked before airpad. Rig: `tests/hatari/library_test.py` (Falcon, TT, ST-2;
  greyed on ST-1), which reads the free memory from the console (`LIBRARY free ...`).
- **The speed rig's layout** (2.18): the Makefile's pads (HOTPAD, OFFPAD, LIBCPAD, ATPAD, UIPAD, QUEUEPAD,
  XFERPAD, FILESPAD, WINPAD, FIELDPAD, AIRPAD), dialogs.c's jump over AIR_SKIP bytes in show_page, win.c's over TOOL_SKIP in tool_layout, and
  `tools/linkorder.py` (libc.o in 2.17's order, `tools/libc.o.order`) keep the code where 2.17 was measured. New code
  goes in the Makefile's LAST, linked after everything; after a common sync, the pads are worked out again from the
  link map against the last release's, and the pairs run. common/tools/linkorder.py (9baded8) has dump and partial
  but not EFTP's --subalign and script, which the Makefile uses: tools/linkorder.py stays until common has them.
- EFTP's FTP client is common's (`common/src/ftp.c`, since the common sync of 3 Dec 2026): a change to it goes to the
  AERA Orchestrator as a patch against common, with its case in `common/tests/ftp`.
- One `EFTP.PRG` for every Atari (guidelines 7.4): the TLS of a Direct
  connection (the user never sees "Falcon mode"; the INF keeps `FALCON=`)
  is the family's `TLS.OVL`, which a TT or Falcon loads when needed. It
  is built in AERA-Atari (`common/tlsovl/TLS.OVL`), copied to `binary/`,
  never built here; the host tests link `common/src/tls.c` and BearSSL.
  Keep the program small enough for a 1 MB ST with STinG.
- FTPS data connections: the TLS handshake comes after the 125/150
  reply (before it, servers deadlock), and resumes the control
  connection's session (vsftpd's require_ssl_reuse).
- `gateway/` is a read-only copy of
  [AERA-Gateway](https://github.com/whomper/AERA-Gateway)'s (eftpgate,
  the other gateways, `aera-gateway`): change it there, with that
  repository's owner session, and bring it here with
  `tools/sync-gateway.sh`. EFTP decides eftpgate's protocol (the login
  form, FTPS session reuse, SFTP and known_hosts, ports 2121 and
  30000-30099): review changes to it there. eftpgate is standard Python
  plus paramiko (Debian: python3-paramiko).
- Before pushing: `make test`, `make itest` (pip install pyftpdlib
  pyopenssl paramiko) and, when the Atari side changes,
  `tests/hatari/net_test.py` and `tests/hatari/secure_test.py` in
  Hatari on the family's machines (`common/tools/machines.py`), all
  running EFTP.PRG: secure_test's ftps and noovl on the Falcon or TT,
  sftp and net_test on `ST-1` too. `make help
  HCP=...` rebuilds `binary/EFTP.HYP` when `docs/GUIDE.md` changes.
- The speed rig, `tests/hatari/speed.py WORK MACHINE`, builds
  `make PROFILE=20 build/prof/EFTP.PRG` and prints each action's longest
  stretch between event calls, on `ST:mono`, `ST:med` and `Falcon-4:16`
  (`EFTP_PROF_PRG=` runs an earlier such build, for before and after).
  Text goes on multiples of 8 (`text_x()`, `win_x0()`): TOS draws the
  system font 6 times as fast there.
- The small C library has no `%o` or floating point: format octal by hand
  and keep `double` out (it pulls in libgcc code that needs a GOT).
- Memory is short on a 1 MB ST with STinG: keep big buffers out of BSS and
  the heap (the control connection reads 2 KB at a time, data 8 KB).

## The next release carries

Kept so nothing known waits behind it (no release of its own for any of these).

- common d6df3b9f (the hub's conn.c fix: Esc or Undo taken during a steady read, `fill()` looks at `conn_stop` after each turn) with CONNPAD 174 keeping the objects after conn.o at 2.27's places modulo 256, and its rig `tests/hatari/esc_xfer_test.py` (Esc during a flowing download ends it within a second; it passes on 2.27's build too, as EFTP's file transfers already looked at the stop: a guard, not a reproduction).

- US English (decided 25 Dec 2026; guidelines 1.8): the text people read swept (Use colors, the INF's COLOR= with its note, GUIDE.md, README's License, DEVELOPING.md, rigs); an old COLOUR= is read once, the new COLOR= wins, only COLOR is written. Searched for colour, grey, centre, licence, organis, optimis, catalogue, behaviour, favour, analys, -ise, cancell, neighbour over README, docs/, ui/, src/ and tests/ (`common/` and `gateway/` are the hub's). Identifiers and file names (`opt.colour`, `colours.c`) stay until next touched. Layout pads to be worked out again from the link map at the gate (strings are a byte shorter).

- "Check box" for "tick box" (decided 26 Dec 2026; guidelines 1.8): GUIDE.md, DEVELOPING.md and the rigs' words swept, searched for tick box, ticked, unticked and tick (the clock tick, the code's comments and names stay).

Before it, 2.27 (19 Dec 2026) carried Download to Library (File > Download to Library... and the file pane's menu, EFTPLIB.OVL in both zips; greyed with no Gateway address, no overlay or under 256 KB free, so on a 1 MB ST), the hot code, read-only data, data and BSS kept at 2.26's places modulo 256 (nfpad, mainpad, avpad, libpad; nf.o is linked now), and `tests/hatari/gemprof.py` (the two rows by function, 2.26 against the candidate). Before it, 2.26 (19 Dec 2026) carried the Transfers list following the running row only while it is in view
(ui/queue.c's `follow`, rig `tests/hatari/follow_test.py`), common to d426d391 and gateway/ to AERA-Gateway 2.1
(eftpgate's throughput figures for the dashboard), QUEUEPAD 154. Before it, 2.25 (15 Dec 2026) carried the
overlap fix and its rig, overlap_test.py on common's WINBOX.PRG, common to df073b88 (FMD_START paired under a
saved screen, TLS.OVL on a 68080, TLS.OVL 1.32), the pads TEXTPAD, POPPAD, TOSPAD, PLATPAD and NETPAD keeping
2.24's layout, and `tests/hatari/dialogs_test.py`.

## Maintenance mode (decided 1 Nov 2026; changed 17 Nov 2026)

EFTP is in maintenance mode while EWeb, EPDF and EPlay go to 1.0 (AERA-Atari, ATARI-APP-GUIDELINES.md, section 8,
as of 8ddb463). Until the owner ends it:
- No new features and no speed rounds of its own.
- **Every family rule holds for EFTP as for the focus apps** (decided 17 Nov 2026: one behaviour across the
  family, and maintenance doesn't mean an app may keep a fault). The AERA Orchestrator notifies EFTP of each new or changed rule and each shared fix; EFTP adopts it, with
  the shared code it needs (a sync of `common/` or `gateway/`), and its row in section 8's table is ticked.
  EFTP's ✗, ~ and ? in that table are work.
- Whether adopting a rule needs a release of its own is reviewed with the owner through the AERA Orchestrator. A release
  only for a security or data-loss fault, a crash or breakage, something outside that stops it working (a
  certificate, a server), or something EWeb, EPDF or EPlay need from it; other fixes, reported faults
  included, gather on `main` and ride it (decided 26 Nov 2026).
- Nothing runs in the background; the session waits for the owner or the AERA Orchestrator.
- Only the owner's explicit word ends this mode, passed on by the AERA Orchestrator.

**Lifted for two items (decided 19 Nov 2026; the AERA Orchestrator passed it on):**
1. Redraws in pieces: the start (525 ms on Falcon-4:256 with NVDI, 1,165 on ST:mono), the whole redraw (545) and the
   resize (580-625 on the ST) drawn in pieces of at most 100 ms; 300 ms or less in one piece (section 8's row).
2. The Keys dialog's line, as approved: "In dialogs: Tab, Space, the arrows reach every control".

The same rules as any release (the regression gate, the pairs against 2.13, the AERA Orchestrator's family check). Maintenance
comes back when both are done. Both done: 2.14 and 2.15 (whole, not in pieces, on
the ST: decided 20 Nov 2026).

**Lifted for the FireBee packages (decided 22 Nov 2026: the other apps native on the FireBee too):** done in
2.16. Maintenance is back since.

**Lifted for work while a transfer runs (decided 29 Nov 2026):** the view (scrolling, selecting, a fault beyond
D19), files added to the running transfer, and waiting files taken out of the queue (several rows selected, Del or
"Remove from the queue"). For 2.19; maintenance comes back with its release.

**Lifted for the room check (decided 28 Nov 2026: a download that won't fit asks, Download anyway or Cancel):**
2.18, with the Transfers header's colour, common abd43e5, gateway/ 1.64 and LOADMAX's rebase. Maintenance is back
since.

**Released for the Gateway wording (decided 22 Nov 2026):** 2.17. 2.16's memory note is in 2.16's own
notes, corrected through the Notes workflow. Maintenance is back since.

Speed: lifted on 13 Nov 2026 for a speed round (2.7, 2.8, 2.9) and back in maintenance since 2.9 (decided 13 Nov 2026). From then on a speed change ships only if
no row of the speed rig is slower beyond one tick (5 ms), paired on Falcon-4:256 with NVDI (guidelines, Speed,
AERA-Atari 098183d).

## UI backlog from the decisions of 9 Nov 2026

**State, 26 Nov 2026: all done.** 1-15 and 16's pick list and window arrows in 2.5 (093097693,
9443153d5); 16's focus ring (f78773f) and `form_loop` onto `dlg_do` (C11, ac44cda) in 2.13; 17 in 2.6
(797bb69). Item 7's Transfers rows keep `100/200KB` (decided 22 Nov 2026). The list below is the record.

AERA-Atari a261597 (`standards/ui/DECISIONS-2026-11-09.md`, MENUS/CONTROLS/WINDOWS, DEVIATIONS rows).
Since 17 Nov 2026 the rest is work (the AERA Orchestrator: section 8's rows, 16's focus ring, `form_loop` onto `dlg_do`, 17),
its shared code in `common/`; anything not decided there, or any visible change beyond it, goes to the AERA Orchestrator first.
Each done item: one line to the AERA Orchestrator with the commit. "The AERA Orchestrator first" = wait until the shared code is in
`common/`.

1. `Write a log`, in the menu and in Settings (D8, MD3). S.
2. `Direct connection`, without `(TLS)` (D9, MD6). S.
3. `Sites... ^K` moves to Options, before Settings; File keeps Quick connect, Disconnect, Quit (D13, MD27).
4. The file pane's context menu says `Sites...`, not `Connect... ^K` (D14, MD19). S.
5. Already there: default Skip (D29, C17); buttons 10 wide (D26, C2). S.
6. About tagline "File transfer for the ST, TT and Falcon" (39; approved 9 Nov) (D49, W22). S.
7. `12 KB of 3.4 MB`, `45%`, `2 min left` (D35, W4); the Transfers rows' `100/200KB` stays until decided. S.
8. Shift+Up/Down in the file panes page by rows - 1 (W6). S, the AERA Orchestrator first (key_shift).
9. One minimum window size: the open check (40 x 16) and `WM_SIZED` (50 x 16) agree (D38, W10). S.
10. Insert opens the context menu; Space still ticks (D16, MD20).
11. While a run goes, the commands that would start another are greyed and their keys do nothing;
    Stop stays live (D19).
12. A black title band in every dialog: Already there, New folder, Rename, pick lists (D22, C4). H.
13. Pop-ups open with the ticked choice over the button (D27, C8); the padding goes once `popup()` adds
    its margin (D15, MD18). S, the AERA Orchestrator first.
14. One bar per running row drawn with the shared `progbar`, in the shared colours (D48, C22). M.
15. INF `WINDOW=x,y,w,h`, `PANES=`, `FONT=name,points`, the old keys read once (D43, D44, W18). M.
    `SORT=` stays.
16. Keyboard reach in dialogs (D25, C6) M; own `form_loop` onto `dlg_do` (C11) H; window arrows to the
    pane under the pointer (D37). All the AERA Orchestrator first.

17. EFTP.INF written only when a setting changed (decided 12 Nov; guidelines 6.1, AERA-Atari a4b8a1a): today
    every quit rewrites it. Fix at the next release made anyway, with a test (quit twice with nothing
    changed: the file untouched, its date kept; one change: written once); the commit names the rule.
    The INF's notes still say "File > Sites": Options > Sites since 2.5.

Settled, nothing to do: Stop acts on the press during a run (D32), the toolbar look (D33), `-DDLG_CLICK`.

## Feature list (the owner's ideas, not started)

Kept so they are not forgotten. Nothing here is work until the owner says so.

None now. TUW-TCP (12 Nov 2026; a tester asked for a third stack): decided 10 Dec 2026: dropped; STinG
and MiNTnet stay the family's stacks.
