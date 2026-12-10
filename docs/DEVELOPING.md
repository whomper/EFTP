# Developing EFTP

What used to be in the README beyond its front page: how EFTP speaks FTP, how it is built and
released, and what each test does. The user guide is [GUIDE.md](GUIDE.md).

## Installing, in full (the README's old Getting started)

| File | What it is |
|---|---|
| `EFTP.PRG` | the program, for every ST, STE, TT and Falcon |
| `TLS.OVL` | the Direct connection (TLS on a TT or Falcon, RSA on the DSP), loaded only when used; an ST leaves it on the disk |
| `CACERT.PEM`, `ROOTS.DAT` | the root certificates for a Direct connection |
| `EFTP.HYP` | the user guide, for EHypView or ST-Guide; the Help key opens it |
| `EFTP.RSC`, `EFTPNV.RSC`, `EFTP.ICN`, `EFTPMK.ICN` | the desktop icon (in the zip's `icons/` folder): `EFTP.RSC` under TOS, EmuTOS, or NVDI with TOS's palette loaded (COLORVDI); `EFTPNV.RSC` under NVDI with its own palette |
| `EFTP-x.y.zip` | all of these together |

1. Copy `EFTP.PRG` into any folder, with `EFTP.HYP`; on a TT or Falcon, for a Direct connection,
   `TLS.OVL`, `CACERT.PEM` and `ROOTS.DAT` too. EFTP has no folder it must be in: it keeps its settings
   (`EFTP.INF`, `EFTP.KEY`) in the folder `EFTP.PRG` is in, however it is started, so one of its
   own keeps them together. To update, copy a new release's files over these; the settings stay.
2. Load STinG (or run MiNT with MiNTnet).
3. Start EFTP, choose **Options > Sites** (^K), make a site with the server's name and your login,
   and press **Connect**. Afterwards **Connect** in the toolbar lists your sites: one click
   connects.
4. Press **Help** in EFTP for the guide.

For FTPS and SFTP servers, see [How it reaches the servers](../README.md#how-it-reaches-the-servers). The
[user guide](GUIDE.md) describes everything else.

**Needs:** TOS 1.04 or newer (TOS 4 on the Falcon), EmuTOS, MagiC or MiNT; 640×200 (ST medium) or
larger; free memory when it starts: about 350 KB, and about 140 KB more for a Direct connection,
which loads `TLS.OVL` (more makes downloads faster); network: STinG (or STiK) on plain TOS, MiNTnet
under FreeMiNT, or MagiC-Net. A Direct connection needs a 68020 or better: a TT or Falcon.

**With STinG, set the Delay in `STING.CPX` to suit the machine:** 10 on a
Falcon or TT, 25 to 50 on an ST, as STinG's manual says. STinG looks at the network card that
often, so it sets the speed of every STinG program: a fast Atari at a long Delay leaves the data
waiting. With a network card that holds only a few packets, also keep STinG's TCP receive window
small, about four full packets (four times the MSS).

**Under TOS, put Atari's `FOLDR100.PRG` first in `AUTO`**, renamed for more room (`FOLDR400.PRG`).
TOS keeps an entry in a small internal pool for every folder a program or accessory has looked
into, and halts with "OUT OF INTERNAL MEMORY" when it runs out; FOLDRxxx makes the pool bigger.

## Everything it does

- **Two panes, like FileZilla:** this Atari's files on the left, the server's on the right, the
  transfers below, with dividers you can drag.
- **Whole folders, both ways:** a folder goes with everything in it, listed all the way down
  before the first file, so the list and the count are complete from the start.
- **Drag and drop** from one side to the other, or double-click, or **Upload** and **Download** in
  the toolbar.
- **A transfer queue** with a progress bar, the speed and the time left for the whole transfer; Done, Skipped, Stopped and
  Failed in colour, and why.
- **Resume:** Stop (Esc) and Retry go on where a file stopped (REST); when the line drops in the
  middle, EFTP connects again by itself.
- **A file already there:** ask, replace, resume, replace if older, or skip, for one file or all of
  them.
- **Names TOS can take:** long names come down as 8+3 (`screenshot-001.png` becomes `SCREEN~1.PNG`),
  always the same for the same folder; capitals go up in small letters; UTF-8 names.
- **Dates kept** both ways (MDTM, MFMT), in your time zone by name.
- **Text and binary:** texts go in ASCII mode by their extension.
- **Secure servers:** FTPS and SFTP through the AERA Gateway on your home network, from any Atari; FTPS
  by a TT or Falcon itself in a Direct connection (TLS 1.2, RSA on the DSP), as in EMail and ECal.
- **Site Manager:** your servers with their logins (passwords encrypted in `EFTP.INF`), the folders
  to start in, anonymous logins; **Quick connect** for the others.
- **File management on both sides:** new folder, rename, delete (folders with what is in them), and
  permissions on the server (`chmod` with tick boxes).
- **Modern but Atari:** one window, a toolbar with tooltips, right-click menus, column titles that
  sort, colour on 16- and 256-colour screens, a Settings dialog with a sidebar, the server's
  messages in a log pane, iconify, help in EHypView or ST-Guide.
- **Hebrew** names, shown in the Atari character set; F10 switches to the Hebrew keyboard.
- **Small and quick:** one program for every Atari, about 200 KB of plain 68000 code, that runs on a
  1 MB ST with STinG; a TT or Falcon loads the TLS (`TLS.OVL`) only for a Direct connection. It runs
  in TT RAM when there is some.

## How it reaches the servers, in detail

Plain FTP goes straight to the server from any Atari. For FTPS and SFTP, like
[EMail](https://github.com/whomper/EMail) and [ECal](https://github.com/whomper/ECal), EFTP goes one
of two ways:

```
ST, STE:     Atari (EFTP) --plain FTP, home LAN--> the Gateway (eftpgate.py) --FTPS or SFTP--> the server
Falcon, TT:  Atari (EFTP + TLS.OVL: TLS 1.2, RSA on the DSP) --------------------------FTPS--> the server
             (a Direct connection; or through the Gateway, as an ST)
```

SFTP always goes through the Gateway, from a Falcon too, and so does FTPS without a Direct connection. EFTP
picks the way from the site's **Protocol** (**Options > Sites**) and **Options > Settings > Gateway**.

- **Through the Gateway.** `gateway/eftpgate.py` is an FTP server for the Atari that speaks FTPS (Python's
  ftplib, resuming the TLS session on every data connection) or SFTP (paramiko) to the server named
  in the login, `sftp:user@host:port`; EFTP writes that for you from the site's Protocol. It checks
  certificates, remembers SSH host keys, and turns text files' line ends for SFTP.
  [AERA-Gateway](https://github.com/whomper/AERA-Gateway) sets it up as a service (below).
- **A Direct connection.** On a TT or Falcon, EFTP does FTPS itself with `TLS.OVL`, the family's
  TLS: [BearSSL](https://bearssl.org/) built for the 68030, the same TLS code as EMail and ECal
  (ChaCha20 first, RSA certificates checked on the DSP56001, sessions resumed); explicit (AUTH TLS) and implicit (port 990). Every data connection resumes the control
  connection's session, which saves the slow part of the handshake and which vsftpd and others
  insist on.

The Gateway's setup, and the Delay, TCP window and `FOLDRxxx` advice are in the user guide
([Secure servers](GUIDE.md#secure-servers-ftps-and-sftp), [What you need](GUIDE.md#what-you-need),
[When something goes wrong](GUIDE.md#when-something-goes-wrong)); the gateway's options in
[gateway/README.md](../gateway/README.md).

![EFTP on a 1 MB ST in high resolution, 640x400 monochrome](st-mono.png)

![The Site Manager, on an SFTP site that goes through the Gateway](sites.png)

![Settings: a sidebar of parts, here Gateway: a Direct connection and the Gateway](settings.png)

## How EFTP speaks FTP

- FTP as servers speak it today (RFC 959, 2389, 3659): FEAT, MLSD listings with exact sizes and UTC
  times, or LIST from older servers (Unix, Windows/IIS and `ls --time-style` formats), SIZE, MDTM,
  MFMT, REST, UTF8, EPSV with PASV as the fallback.
- Passive mode only: the Atari makes every connection itself, so it works from behind any router; a
  server that gives an address only its own network can reach is reached by the address it was
  found at.
- The window stays alive during a transfer: you can move windows, the progress shows, and Esc or the
  **Stop** button stops it.
- Keeps the line open while you look around (NOOP every minute), and offers to connect again if the
  server hangs up anyway.
- Hidden files on request, folders above files, sort by name, size or date.
- A protocol log (`EFTP.LOG`) with every line timed to the hundredth of a second and the passwords
  left out; at quit it says where EFTP kept you waiting longest (the four longest stretches).
- `EFTP.INF` in capitals, each setting with a note above it and an empty line after it, as EMail's.
- The help: `EFTP.HYP` for EHypView or ST-Guide, opened by the Help key.

EFTP shares a lot with [EMail](https://github.com/whomper/EMail),
[ECal](https://github.com/whomper/ECal) and [ClaudeST](https://github.com/whomper/ClaudeST): the same
freestanding TOS runtime, GEM bindings and STinG client, the same window with panes, dialogs,
colours and Settings, and icons drawn the same way.

## Building

```sh
sudo apt install gcc-m68k-linux-gnu python3 zip   # Debian/Ubuntu; no MiNTLib needed
make                         # binary/EFTP.PRG, TLS.OVL (common's, as it is), ROOTS.DAT
make help HCP=/path/to/hcp   # binary/EFTP.HYP from docs/GUIDE.md
make dist                    # dist/: each of a release's files, and EFTP-x.y.zip
make icons                   # icons/: EFTP.RSC, EFTPNV.RSC, EFTP.ICN, EFTPMK.ICN
```

`make test` and `make itest` are under [Tests](#tests).

The ST-Guide help file `binary/EFTP.HYP` is made from `docs/GUIDE.md` by `tools/mkhelp.py` and the
HCP compiler from the [hypview](https://github.com/th-otto/hypview) project
(`common/tools/build-hcp.sh DIR` builds it).

**Versions and releases.** `binary/` and `dist/` are what make builds; they are never committed,
and a build changes no tracked file. `VERSION` holds the last release, major.minor (e.g. 1.40). Every
build shows it as it is in the About box: only releases leave the build machine. To
release: `tools/bump.py`, commit and push, then **Actions > Release > Run workflow** on `main` with
what is new. [`.github/workflows/release.yml`](../.github/workflows/release.yml) tests, builds the
program and the help file, tags the commit `vX.Y` and publishes the files and the zip as a GitHub
Release with those notes. Pushing a tag `vX.Y` made with `git tag -a` does the same, with the tag's
message as the notes.

No MiNTLib is needed: the program is freestanding (its runtime is in `common/atari/`) and
`common/tools/elf2tos.py` writes the TOS executable. It is built for the 68000, so it runs on every
Atari from the ST to the Falcon. The TLS for a Direct connection is not in it: `TLS.OVL`, the
family's, is built in AERA-Atari from common's `tls.c` and BearSSL (`common/third_party/bearssl`)
for the 68030, and comes here with `common/` (`common/tlsovl/TLS.OVL`); `make` copies it next to
the program, never builds it. The tests on this computer link `tls.c` and BearSSL directly. `common/tools/mkroots.c` decodes `CACERT.PEM` (from `common/certs/`) into
`ROOTS.DAT`. The desktop icon is the family's: its drawing, in 256 colours, 16 and black and white,
is `common/icons/EFTP.txt` (change it in AERA-Atari), and `make icons` (`common/tools/appicon.py`)
makes `icons/`, `ui/icon.h`, `ui/icon16.h`, `ui/icon256.h` and the pictures in `docs/` from it.
`EFTPNV.RSC` is `EFTP.RSC` with its 256-colour image on NVDI's own 256 colours, which share only
4 with TOS's.

## Tests

Every release is tested on a real Falcon (TOS 4.04, NVDI, an accelerated 68030) before and after it goes
out, and EFTP is in daily use there. The emulated rigs below add the machines nobody here owns: the ST, STE,
TT, FireBee and a 68060 are tested in emulation only.

The FTP core (`src/`) also builds on Linux, where it is tested against a real FTP server before it
runs on the Atari:

```sh
make test     # listing parsers (Unix, DOS, MLSD), PASV/EPSV, 8+3 names, paths, text mode,
              # sorting; the fuzz inputs again (tests/fuzz/seeds)
make fuzz     # whole FTP sessions and listings from libFuzzer (clang),
              # the control and data connections each with their own part
make itest    # against pyftpdlib: logins, MLSD and LIST, files and folders both ways,
              # resume, text mode, UTF-8 names; FTPS with EFTP's own TLS (explicit,
              # implicit, RSA and ECDSA, sessions resumed, wrong certificates refused);
              # the gateway against an SFTP and an FTPS server
              # (pip install pyftpdlib pyopenssl paramiko; openssl on the PATH)
make cftest   # the FireBee build's core under qemu-m68k -cpu cfv4e (apt install qemu-user)
```

`make cftest` links `tests/coldfire/core.c` with the FireBee build's own ColdFire objects (`build/cf/`),
with `EFTP.PRG`'s (run as a 68030) and with the host's build, and runs the listing parsers, PASV and
EPSV, and whole sessions (the login, FEAT, a listing, SIZE, MDTM, a download, QUIT, through
common's `conn.c`) on `tests/fuzz`'s seeds and 2000 changed copies of each. The ColdFire's answers
must be the 68000's byte for byte, and the host's but for numbers of 32 bits or more.

`tests/hatari/` runs EFTP itself in the [Hatari](https://hatari.tuxfamily.org/) emulator with
[EmuTOS](https://emutos.sourceforge.io/), with Xvfb and xdotool:

```sh
python3 tests/hatari/net_test.py /tmp/eftp-net Falcon              # a real FTP server; or ST-1, ST, TT
python3 tests/hatari/secure_test.py /tmp/eftp-sec Falcon           # Direct FTPS; SFTP via eftpgate; no TLS.OVL
python3 tests/hatari/esc_test.py /tmp/eftp-esc Falcon             # Undo cancels every dialog, Esc empties a field
python3 tests/hatari/disk_audit.py /tmp/eftp-disk Falcon          # disk access against its budgets (6.5)
python3 tests/hatari/clock_test.py /tmp/eftp-clock Falcon         # times right on a fast 200 Hz clock
python3 tests/hatari/font_test.py /tmp/eftp-font Falcon:16         # a GDOS font chosen, kept, drawn
python3 tests/hatari/toolbar_font_test.py /tmp/eftp-tb Falcon-4:16  # the toolbar the same with an 8x8 window font
python3 tests/hatari/field_test.py /tmp/eftp-field Falcon         # fields hold more than they show
python3 tests/hatari/settings_air_test.py /tmp/eftp-air ST:med  # Settings: a row of air above OK, page switches clean
python3 tests/hatari/scroll_test.py /tmp/eftp-scroll ST:mono   # the window's arrows: one click one line, a hold several, idle and uploading
python3 tests/hatari/hold_test.py /tmp/eftp-hold Falcon-4:16     # Ctrl+T held while a run goes: EFTP still there, Esc stops it
python3 tests/hatari/speed.py /tmp/eftp-speed ST:mono             # each action's longest stretch
python3 tests/hatari/screenshots.py /tmp/eftp-shots               # the pictures in docs/
python3 tests/hatari/screenshots.py /tmp/eftp-show showcase      # the README's picture
python3 tests/hatari/firebee_test.py /tmp/eftp-fb FireBee:256      # each package's EFTP.PRG names the other
```

The machines are the family's (`common/tools/machines.py list`): `ST-1` (1 MB), `ST`, `TT`, `Falcon`
and `Falcon-4`, all running `EFTP.PRG` with `TLS.OVL` next to it, with EmuTOS 1.4, which `machines.py` fetches, or
with your own TOS 1.04 and 4.04 when they are in `~/.aera/tos` (`AERA_TOS=emutos` for EmuTOS's).
`net_test.py` boots one, where EFTP connects from the
Site Manager, downloads a folder, uploads one by dragging it, answers "already there" with Skip, and
stops and resumes a download; the test checks every byte on both sides. After
`make -C common/tests/av` it also hands EFTP a file the way a desktop does (VA_START). Hatari has no
network card, so `FAKESTNG.PRG` (the family's, in `common/tools/fakesting/`) stands in for STinG and
carries EFTP's connections over the emulated serial port to `serial_bridge.py`; it's for the
emulator only, so never install it on a real Atari.
`disk_audit.py` counts EFTP's own GEMDOS calls in Hatari's trace for a 1 MB download, a 1 MB
upload, a folder of 20 files and a folder of 200 listed, and fails above the family's budget
(guidelines 6.5): one open a file, writes of 8 KB or more, reads of 16 KB or more, no lookup a file,
the dates right both ways, at most one Dfree a job.
`secure_test.py` does the same against secure servers: FTPS in a Direct connection (TLS.OVL, RSA on
the emulated DSP, every data connection resuming the TLS session) and SFTP through `eftpgate.py`,
and checks the files' bytes and line ends; then, without `TLS.OVL`, that switching a Direct
connection on says so in an alert and the log, and EFTP goes on.
`font_test.py` chooses the first monospaced GDOS font in Options > Font and checks that both panes
redraw in it, Hebrew file names too, that it is kept in `EFTP.INF` and that EFTP draws its folder
whole in it when started again. It needs a GDOS: with `AERA_WITH_NVDI=1`, `machines.py` installs
NVDI on the Falcon from your own copy (see its notes); without one it says so and passes.
`toolbar_font_test.py` boots twice, with the default font and with `FONT=System,8`, and checks that
the toolbar is as tall and its buttons the same pixel for pixel: they are the AES's, sized by its
font, whatever the window's (on `Falcon-4:16` and `ST:mono`).
`field_test.py` types, with the keyboard alone, more than the Site Manager's fields show: a user,
a password of 60 and a server folder, edited with ClrHome, Delete and Shift+Right, ^C ^V ^X;
then renames a server file to a name longer than its field. It checks `EFTP.INF`, the server's
login and folder, the clipboard and the new name (guidelines 5.4).
`firebee_test.py` starts the standard `EFTP.PRG` on the FireBee stand-in (a 68060 Falcon with FireTOS's
cookies, `_CF_` among them), or the FireBee build (`binary/eftpfb.prg`, the FireBee package's `EFTP.PRG`)
on any other machine, and checks that it shows its alert naming the other package and goes when Return is pressed: the desktop as it was, no `EFTP.LOG`, no
`CRASH.LOG`, `EFTP.INF` untouched. The FireBee build's GEM, screen and speed are a real FireBee's.
`speed.py` runs EFTP built with `make PROFILE=20`, which reports to Hatari's console every stretch
of 20 ms or more between its event calls. It starts EFTP, clicks and moves along a list, opens and
closes Settings, opens a folder of 300 files and a server's folder of 400, scrolls, resizes the
window and downloads a file. It prints each action's longest stretch against the guidelines' times
("Speed": `ST:mono`, `ST:med` and `Falcon-4:16` are its machines) and fails when one is over.

### Corpus

The rigs run on what users open as well as on small made-up inputs (guidelines 1.7). Nothing in the
corpus is a real server's listing or anyone's files: each case is made to match what the server sends,
column for column, by `tests/corpus/mklistings.py` into `build/corpus/`, the same every time, and
`make test` parses each with the core's parsers (`tests/unit.c --corpus`) and checks its entries,
folders and first and last names.

| Case | What it exercises |
|------|-------------------|
| `vsftpd-typical` (60), `vsftpd-heavy` (3,000) | vsftpd 3.0 as on a Debian box or a Raspberry Pi: `ftp ftp` owners, this year's dates with the time and older ones with the year, links with `->` |
| `proftpd-typical` (80), `proftpd-heavy` (2,500) | ProFTPD 1.3 on a web host: a `total` line, long owner and group names, links |
| `nas-typical` (120) | a NAS's FTP service: every permission bit set, `admin users`, UTF-8 names with accents |
| `iis-typical` (47), `iis-heavy` (1,997) | IIS on Windows: MS-DOS style lines, 12-hour times, `<DIR>` |
| `pureftpd-mlsd-typical` (70), `pureftpd-mlsd-heavy` (3,000) | Pure-FTPd's MLSD facts: `type`, `size`, `modify`, `UNIX.mode`, links as `OS.unix=symlink` |
| `filezilla-mlsd-typical` (60) | FileZilla Server's MLSD: `cdir`, `perm` |

Every case has names as people give them: spaces, capitals, several dots, `%`, `#`, `,` and `;`, a
leading dash, and accented letters in UTF-8.

### Pictures

The README's picture, `docs/screenshot.png`, is made by `screenshots.py WORK showcase`, as the family's
rule for showcase pictures has it (guidelines 1.5): EFTP on the reference configuration (a Falcon in
640 x 480 with 256 colours, TOS 4.04 and NVDI), a folder sent each way and a download under way, saved
as a palette PNG with the pointer taken out. Everything in it was made for the picture: the server's
and the Atari's files have made-up names and hold random bytes, and the server is the rigs' own
(pyftpdlib on this computer). No one's real files are in it.

## Source

```
src/      the FTP core: the protocol and its listings (ftp.c), the transfer queue
          and names (xfer.c), settings and sites (store.c)
ui/       the GEM program: the window and its panes, the file lists, the transfers,
          dialogs, menus, the toolbar, fonts, colours, the About box
atari/    plat_tos.c: files, folders and time on GEMDOS
common/   code shared with the other AERA programs (from AERA-Atari): the TOS runtime
          (start-up, system calls, a small C library, AES/VDI, TCP over STinG/STiK
          or MiNTnet with a DNS client), the connection, TLS.OVL and its loader,
          charsets, time zones, the menu bar, help, drag and drop, BearSSL, the
          DSP RSA, bidi, dates, passwords, the root certificates, build tools
gateway/  the AERA gateways (eftpgate.py is EFTP's) and aera-gateway, their installer:
          a copy of AERA-Gateway's; change it there, then run tools/sync-gateway.sh
tests/    unit, fuzz and integration tests, the Hatari test rig
tools/    the help builder, sync-common.sh, sync-gateway.sh, bump.py, add_to_emuicon.py
icons/    the desktop icon (RSC and ICN files), from make icons
docs/     the user guide (GUIDE.md, the source of EFTP.HYP) and pictures
binary/   what make builds for the Atari (not committed: the releases have it)
dist/     a release's files, from make dist (not committed)
```
