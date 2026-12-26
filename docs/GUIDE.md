# EFTP user guide

EFTP is an FTP program for the Atari ST, STE, Mega ST/STE, TT and
Falcon, a Falcon with a CT60/CT63, and the FireBee. It copies files and whole folders between your Atari and an FTP
server, both ways, and looks after the details a modern FTP program
does: resuming a transfer that stopped, names TOS can take, the files'
dates, text and binary files. Secure servers too: FTPS (FTP over TLS)
and SFTP (over SSH), through the Gateway on your home network, or
FTPS by a TT, Falcon or FireBee itself.

## What you need

- An Atari with TOS 1.04 or newer (TOS 4 on the Falcon), EmuTOS, MagiC or
  MiNT, and a screen of at least 640×200 (ST medium); 640×400 (ST high)
  or the Falcon's 640×480 show more of each list
- Free memory when EFTP starts (after your TCP/IP stack and
  accessories): about 350 KB (it runs on a 1 MB ST with STinG), and
  about 140 KB more for a Direct connection, which loads `TLS.OVL`. More
  memory makes downloads faster: it holds the file until it is all
  there (see [Moving files](#moving-files))
- Under TOS, Atari's `FOLDR100.PRG` first in your `AUTO` folder,
  renamed for more room (`FOLDR400.PRG`): TOS keeps an entry in a
  small pool for every folder a program has looked into, and halts
  with "OUT OF INTERNAL MEMORY" when it runs out
- A TCP/IP stack:
  - **STinG** on plain TOS (or STiK), or
  - **MiNTnet** under FreeMiNT (with or without GlueSTiK), or MagiC-Net
- A server: on the internet, on your NAS or router, or on a Linux
  computer at home. Plain FTP needs nothing else, on any Atari. For FTPS
  and SFTP servers, see [Secure servers](#secure-servers-ftps-and-sftp):
  the Gateway (any Atari), or a Direct connection for FTPS
  (a TT or Falcon)

## Installing

The files are in the latest release on EFTP's GitHub page
(github.com/whomper/EFTP/releases), in two packages with the same names
in them: `eftp-x.y.zip` for the ST, STE, TT and Falcon (a CT60/CT63
too), and `eftp-x.y-firebee.zip` for the FireBee, whose `EFTP.PRG` and `TLS.OVL`
are built for its ColdFire. Take the one for your Atari:

| Your Atari        | Copy                         | Secure servers                       |
|-------------------|------------------------------|--------------------------------------|
| Falcon, TT        | `EFTP.PRG`, `TLS.OVL`, `CACERT.PEM`, `ROOTS.DAT` | FTPS by itself (a Direct connection), SFTP through the Gateway |
| CT60, CT63        | `EFTP.PRG`, `TLS060.OVL`, `CACERT.PEM`, `ROOTS.DAT` | FTPS by itself (a Direct connection), SFTP through the Gateway |
| FireBee           | `EFTP.PRG`, `TLS.OVL`, `CACERT.PEM`, `ROOTS.DAT` | FTPS by itself (a Direct connection), SFTP through the Gateway |
| ST, STE, Mega ST  | `EFTP.PRG`                   | FTPS and SFTP through the Gateway    |

`TLS.OVL` is the TLS for a Direct connection, the same file in every
AERA program: EFTP loads it only when a Direct connection needs it, so
an ST never does. The FireBee package's is the same TLS built for its
ColdFire. `TLS060.OVL`, in the standard package, is the same TLS built
for the 68060 of a CT60 or CT63: on a 68060 EFTP loads it when it is
beside `EFTP.PRG`. A program from the wrong package says so and
goes: the standard `EFTP.PRG` on a FireBee, or the FireBee's on an ST, a
TT or a Falcon, names the package to install. If you used `EFTPST.PRG` before, delete it: its
settings are `EFTP.PRG`'s.

EFTP can live in any folder, on any drive: there is no folder it must
be in, and none to make first. A folder of its own keeps its files
together, because EFTP keeps everything in the folder `EFTP.PRG` is in,
whether the desktop or another program starts it:

```
EFTP.PRG      the program
EFTP.HYP      this guide, for EHypView or ST-Guide (the Help key opens it)
TLS.OVL       a Direct connection: the TLS, loaded when needed (TT, Falcon, FireBee)
TLS060.OVL    the same for a CT60/CT63's 68060
EFTPLIB.OVL   Download to Library: the Library in the Save dialog, loaded while it is used
CACERT.PEM    a Direct connection: the root certificates (copy them here)
ROOTS.DAT     a Direct connection: the same, decoded ahead of time
EFTP.INF      settings and sites (each setting has a note above it)
EFTP.KEY      the key the passwords in EFTP.INF are encrypted with
EFTP.LOG      protocol log, when switched on
CRASH.LOG     what happened, if EFTP ever crashes
SEED.DAT      a Direct connection: randomness kept for the next start
SIGS.DAT      a Direct connection: certificate signatures already checked
```

You copy the program and the guide, and for a Direct connection
`TLS.OVL` and the two certificate files, and for Download to Library `EFTPLIB.OVL`; EFTP makes the others when it needs them.
`ROOTS.DAT` only saves time: without it, or when `CACERT.PEM` has
changed, EFTP reads `CACERT.PEM` itself the first time (slower) and
writes a new `ROOTS.DAT`.

To update EFTP, copy the new release's `EFTP.PRG`, `EFTP.HYP`, and on a
TT, Falcon, CT60/CT63 or FireBee `TLS.OVL` (`TLS060.OVL` on a CT60/CT63), `CACERT.PEM` and `ROOTS.DAT`, and on any Atari `EFTPLIB.OVL`, from the
package for your Atari, over the old ones. A FireBee that has
`TLSFB.OVL` from an older release no longer needs it. `EFTP.INF`
and `EFTP.KEY` stay as they are, and with them your settings, sites
and passwords.

Start it. This guide is also in `EFTP.HYP`, a hypertext: with EHypView,
ST-Guide or HypView running (as an accessory, or as a program under
MultiTOS or MagiC), the Help key or **Help > EFTP help** opens it, from
next to `EFTP.PRG` or from the viewer's own help folder. The viewer that
`STGUIDE=` names in the AES's environment (MiNT's `XAAES.CNF`, MagiC's
`MAGX.INF`) is asked first, and on MiNT and MagiC started when it isn't
running. Without a
viewer, Help says how to get one and offers the list of keys instead;
**Help > Keys** shows that list at any time.

The desktop icon, two folders (a gold one here, a blue one on the
server) with an arrow each way, is in the release (in the zip, in `icons/`): `EFTP.RSC` for
the resource editors, `EFTP.ICN` and its mask `EFTPMK.ICN`. Take `EFTP.RSC` under TOS,
EmuTOS, or NVDI with TOS's palette loaded (COLORVDI); under NVDI with its own palette take
`EFTPNV.RSC`, whose 256-color image is drawn in NVDI's colors.

## The window

One window, like a modern FTP program:

- **The toolbar** along the top: Connect (Disconnect while connected),
  Upload and Download with arrows in the colors files go in (terracotta
  up to the server, green down to the Atari), the server's name with a
  light that is green while connected, and Stop, red while a transfer
  runs. Rest the mouse on a button to see what it does. In a narrow
  window the buttons say Open (Close), Up and Down, and "Offline" stands
  for "Not connected".
- **This Atari** on the left: the folder you're in, folders first with
  amber folder icons, then the files with their size and date; the
  header says how many there are and how much room the drive has left.
  Above a drive's root is the list of drives; a click on the header
  (`C:\`) opens a menu of the drives, for another drive at once.
- **The server** on the right, the same way: the folder on the server,
  with the permissions in the tooltip of each file.
- **Transfers** across the bottom: every file and folder you send, with
  a progress bar and the speed while it goes, then Done (in green),
  Skipped, Stopped or Failed (in red) and why. While a transfer runs,
  its header says how many files and bytes have gone of all of them,
  and the time left for the whole transfer.
- **The info line** under the title: what EFTP is doing (in a transfer,
  the time left, the same as the Transfers header's, which changes every
  10 seconds or with the next file; each row in Transfers has its own
  file's time to the second), and at the end of a transfer how much went in what time.

The dividers between the panes can be dragged, the size box is at the
bottom right, and EFTP remembers both. The pane you clicked last has the
keyboard: its header is dark. Tab moves the keyboard to the next pane.

Where the AES can iconify windows (MultiTOS, MagiC, XaAES, N.AES), the
window has the iconify button: EFTP shrinks to its icon, with how far
the transfer has got under it ("42%"). Transfers go on while it is
iconified.

Click a column title to sort the lists by name, size or date; click it
again for the other way round.

## Connecting

**Connect** in the toolbar lists your sites: click one and EFTP
connects to it. Under them are **Sites...** and **Quick connect...**.

**Options > Sites** (^K) opens the Site Manager: your sites on the left,
the chosen one's settings on the right. Double-click a site, or choose
it and press Connect.

| Field          | What to type                                                     |
|----------------|------------------------------------------------------------------|
| Name           | a name for the list, e.g. "Atari archive"                        |
| Server, Port   | the server's name (ftp.example.org) or IP address, port 21 as a rule |
| FTP, FTPS, FTPS 990, SFTP | the four buttons under Port: FTP; FTPS (AUTH TLS, port 21); FTPS 990 (implicit TLS, port 990); SFTP (port 22): see Secure servers; choosing one sets its usual port |
| Log in anonymously | for public archives; no user or password needed                |
| User, Password | your login; the eye button shows the password                    |
| Server folder  | where to start on the server, e.g. `/pub/atari`; empty: where the login starts |
| Atari folder   | where to start on the Atari, e.g. `D:\DOWNLOAD`; the `...` button picks it with the file selector |
| Files go       | By type (text files as text, see below), As text (all of them), or Binary (all of them) |

New, Copy and Del under the list add, copy and remove sites; Save keeps
the changes without connecting, Cancel forgets them. Passwords are kept
encrypted in EFTP.INF, with a key in EFTP.KEY.

A field takes more than it shows: a long folder, server name or
password scrolls as you type, up to 159 characters for a folder and 63
for a server, user or password. Left and Right move in it (with Shift: to the start or
the end), Clr/Home goes to the start.

**File > Quick connect** connects to a server without making a site:
its name, a port and protocol, and a login (none: anonymous). Check "Keep it in the
site list" to make it a site after all.

EFTP uses passive mode, as every modern FTP program does: the Atari
opens every connection itself, so it works from behind any home router.
When a server behind a router gives an address only its own network can
reach, EFTP uses the address it reached the server by.

While you look at things, EFTP tells the server every minute that it's
still there (Settings > Connection), as servers hang up on a quiet line.
If one does, EFTP says so and offers to connect again, to the folder
you were in. **File > Disconnect** (^D) closes the connection.

## Secure servers: FTPS and SFTP

Plain FTP sends everything as it is, the password too. Most servers on
the internet now want **FTPS** (FTP over TLS, the same encryption as
https) or **SFTP** (file transfer over SSH, a different protocol on port
22). An 8 MHz ST can do neither, so EFTP gets there one of two ways,
like EMail and ECal:

```
any Atari:   Atari (EFTP) --plain FTP, home LAN--> the Gateway (eftpgate.py) --FTPS or SFTP--> the server
TT, Falcon, FireBee:  EFTP.PRG (TLS 1.2; a Falcon: RSA on the DSP) ---------------------FTPS--> the server
```

- **Through the Gateway.** The AERA Gateway, on your home network,
  takes EFTP's plain FTP and speaks FTPS or SFTP to the server; it is
  set up as below. Any
  Atari can use it, a Falcon too, and SFTP always goes this way. The
  Gateway goes only to
  servers on the internet: for one on your home network (a NAS, say),
  add `--allow-local` to the install line.
  The Gateway checks the servers' certificates, and remembers
  an SSH server's key the first time and refuses the server if it
  changes. Everything else is as with FTP: resuming, dates, text files
  (the Gateway turns their line ends for SFTP servers, which have no text
  mode), permissions.
- **A Direct connection.** On a TT, Falcon or FireBee EFTP speaks FTPS itself,
  TLS 1.2 with BearSSL, as EMail and ECal do. Switch it on with
  **Options > Direct connection** or in Settings > Gateway. It
  needs a 68020 or better (a TT, a Falcon, a CT60/CT63 or a FireBee), and `TLS.OVL` (`TLS060.OVL` on a 68060) and
  `CACERT.PEM` next to `EFTP.PRG`, with `ROOTS.DAT` to start faster;
  EFTP loads `TLS.OVL` as you switch it on, and says so at once if it
  is missing. **Check certificates
  on the DSP** lets the Falcon's DSP56001 do the RSA arithmetic, much
  faster than the 68030. Every list and file goes over its own
  encrypted connection; EFTP resumes the first connection's TLS session
  for them, which saves the slow part of the handshake (and which many
  servers insist on).

Give the site its real server name and press its button (FTPS, FTPS 990
or SFTP) in Options > Sites; EFTP decides the way from that and the
settings. The
status line says which: "Connected to ftp.example.org - TLS 1.2,
ECDHE-RSA, ChaCha20-Poly1305", or "... through the Gateway - SFTP", and the
server's name in the toolbar shows it in its tooltip.

In a Direct connection the 68030 decrypts every byte itself, so transfers are
slower than through the Gateway. The clock must be right for certificates
to check out.

### Setting up the Gateway

How to set up the AERA Gateway is in its
[README](https://github.com/whomper/AERA-Gateway#readme). EFTP's part
of it is installed with your Atari's address in place of ATARI_IP:

```
sudo aera-gateway install ftp --allow ATARI_IP
```

(`aera-gateway install all` sets up all the AERA gateways, EFTP's among
them.) To see that it runs: `aera-gateway status`.

Then in EFTP: Options > Settings > Gateway, Through the Gateway: the
Gateway's address, port 2121. AERA-Gateway's README has the Gateway's
options and what to do when something doesn't work.

## Moving files

To copy files or folders from one side to the other:

- double-click a file (or press Return), or
- select some and press **Upload** or **Download** in the toolbar
  (^T sends the selection of the pane with the keyboard), or
- **drag** them to the other pane, or onto the transfers.

Select with a click; Shift+click adds or removes one, Control+click
selects everything from the last one clicked; Space selects the file
under the cursor and moves on; ^A selects everything. A letter jumps to
the next name starting with it.

A folder is copied with everything in it. Before the first file goes,
EFTP lists the folder and every folder in it, all the way down, so the
transfers show every file from the start, and the count and the time
left are right. Then each folder is made on the other side, and its
files follow.

Double-click a folder (or Return) to open it, `..` or Backspace goes up.

While files go, the window stays alive: other windows can be moved and
the progress shows. Esc, Undo or the red Stop button stops the transfer.

While a transfer runs you can also:

- **look around**: scroll both panes and the transfers, select files,
  and open folders on the Atari. The transfers list goes with the file
  that is running; scroll it away and it stays where you put it, until
  you scroll back to show the running file, and it goes with it again;
- **add files**: select more on either side and press **Upload** or
  **Download** (^T), drag them across, or double-click a file on the
  server. They go to the end of the transfer that is running, and a
  folder is listed when its turn comes. If they won't fit on the drive,
  you are asked as before.
- **take files out**: in the transfers, select the ones still waiting
  (Shift+click adds or removes one, Control+click selects everything
  from the last one clicked, ^A all of them) and press **Del**, or
  right-click and **Remove from the queue**. They show "Removed" and are skipped, and
  their rows go when the transfer ends. The file being transferred
  stays.

What needs the connection for itself waits until the transfer ends:
opening a folder on the server, renaming, deleting, new folders and
the other menus.

A download gathers in memory and goes to the disk in one go when it
has all come, so the disk doesn't hold up the line while it works. EFTP
uses TT RAM when the computer has it; otherwise as much ST RAM as is
free, leaving a little for GEM and your accessories. A file bigger than
that memory goes to the disk each time the memory is full. The log
shows which memory was used ("the file gathers in TT RAM"), and there
is a short pause at 100% while the file is written.

### Download to the Library

A file of the server's can go straight into the AERA Library, the family's
Document Library on the Gateway (the Pi), without a stop in an Atari folder.
Mark one file on the server's side and choose **File > Download to Library...**,
or **Download to Library...** in the right-click menu of the file. The
family's Save dialog opens, with **Library** at the end of its drive pop-up
(**Lib** on the button): choose the Library, a folder in it, and the name,
and press **Save**. The file comes down as a row of the Transfers, as any
download does, and is put into the Library when it is complete. The Library
keeps it exactly as the server has it, with no change of line ends. In the
same dialog an Atari drive is a plain download to the folder you choose.

The command needs the Gateway's address in **Settings**, `EFTPLIB.OVL` in
the folder of `EFTP.PRG`, and room for it: it is loaded while the dialog is
open and again for the store, never while the file comes down, and EFTP keeps
256 KB of its own free. Where any of these is missing the item is grayed.
An ST with 1 MB and STinG has too little room for it: it is grayed there; an
ST with 2 MB has plenty. One file at a time: a folder or several files
cannot be marked for it.

## From other programs

Files and folders handed to EFTP while it runs, by a desktop such as
Thing, jinnee or Gemini (or any program, with the AV protocol's
VA_START), go to the server folder shown, as if dragged there from the
left. Connect first: without a connection EFTP says so. Under MultiTOS,
MagiC or XaAES you can drag them onto EFTP's window too. While a
transfer runs, a drop is refused: drop them again when it is done.

**Copy** (^C, Edit > Copy) puts the full names of the files you chose on
the clipboard, a line each: `C:\GAMES\STARGLD.PRG` on the left,
`/pub/atari/demo.zip` on the server. In dialogs, ^C copies a field, ^X
cuts it and ^V pastes into it (a host name or a long folder, say);
nothing is ever copied out of a password field, but you can paste one
in.

## Names

TOS takes names of 8 letters and an extension of 3, in capitals, and no
spaces. Names coming from the server are made into such names, as
Windows does with long names: `screenshot-001.png` becomes
`SCREEN~1.PNG`, `screenshot-002.png` `SCREEN~2.PNG`, `Cuddly
Demos.st` `CUDDLY~1.ST`. The same server folder always gives the same
names, so a file downloaded again lands on its earlier copy.

Under MiNT or MagiC, EFTP reads the Atari's folders by their long names
on a drive that has them (FAT32 or VFAT, ext2), and sends them up as
they are. With such a drive, switch off Settings > Names > Shorten long
names, and names coming down keep theirs too.

Going up, the Atari's capitals become small letters, as on most servers
(`README.TXT` becomes `readme.txt`); Settings > Names switches that off.
Names with Hebrew or accented letters are sent in UTF-8 when the server
says it uses it, and shown in the Atari's letters.

## When a file is already there

Settings > Transfers says what happens when a file is already on the
other side:

- **Ask** (the first time): EFTP shows the file, the size of both, and
  asks: **Replace**, **Resume** (go on where the copy there stopped,
  when it is smaller) or **Skip**, the default (Return); check "The same for the others" to
  answer for the rest of the transfer; Esc stops the transfer there,
  the file left as it is
- **Replace it**, **Resume where it stopped**, **Skip it**: always
- **Replace it if older**: only when the one coming is newer

## When the disk is too full

Before the first file of a download comes, EFTP adds up what the whole
download needs on each drive it goes to (the folders too, listed all the
way down) and compares it with the room the drive has free. If it won't
fit, an alert says how much it needs and how much is free, and asks:

- **Download anyway**: it starts as usual; if the drive fills, the file
  being written then fails
- **Cancel** (Return, Esc): nothing is downloaded, and its files show
  "Failed: not enough room on C:" in the list. Make room on the drive,
  then **Transfers > Retry the failed ones**.

A file the copy on the Atari replaces, or resumes, needs only the
difference. A text file is counted a little larger, for the CR each line
gets. A file whose size the server doesn't give can't be counted, and a
drive that doesn't say how much room it has (some MiNT file systems) isn't
checked.

## Stopping and resuming

Stop (Esc) ends a transfer at once; what has come so far is written to
the disk, and the file shows "Stopped at ..." in the list. **Transfers > Retry the failed ones** goes on where each one
stopped (FTP's REST: only what is missing comes over the line). If the
connection goes in the middle of a transfer, EFTP connects again by
itself and goes on the same way.

**Transfers > Clear the finished ones** and **Clear the list** tidy the
list; when files are still waiting, Clear the list asks first: "Take the
waiting files off the list too?" (Clear or Cancel). Del removes the
selected rows, and so does their right-click menu. Quit asks the same
way when files are still waiting: "Some files are still waiting to be
transferred. Quit anyway?" (Quit or Cancel).

## Text and binary

Most files are sent as they are (binary). Texts go "as text", in FTP's
ASCII mode: the server changes the line ends as its system wants, and
EFTP adds the Atari's CR to lines that end in LF alone. Which files are
texts goes by their extension, the list in Settings > Transfers (TXT,
ASC, DOC, ME, NFO, DIZ, HTM, HTML, INF at first). A site can send
all its files as text, or all as binary, instead.

## Managing files

The **Local** menu works on this Atari's files (the left pane), the
**Remote** menu on the server's (the right pane), whichever pane has
the keyboard. The right-click menu and the keys work on the pane they
are used in:

- **Upload** (Local) and **Download** (Remote), ^T
- **New folder** (^N)
- **Rename** (^E)
- **Delete** (Del): files, and folders with everything in them, after
  asking
- **Permissions** (^I), on the server: read, write and run for the
  owner, the group and the others, with the number (`644`) as you check
- **Refresh** (^R, Esc): read the list again (the keys read both)

**Options > Show hidden files** shows names starting with a dot on the
server and files with the hidden attribute on the Atari.

## Dates and the time zone

Copies keep their originals' dates (Settings > Transfers): files coming
down get the date the server has, files going up get theirs on the
server too, when the server can (MFMT). Servers give times in UTC, so
EFTP needs your time zone, by its name, in Settings > Connection:
`Europe/London`, `Asia/Jerusalem`, ... summer time follows by itself.
Under MiNT or MagiC EFTP finds it from TZ when it is set; otherwise it
uses UTC until you choose one.

## Server messages

**Transfers > Server messages** (^L) shows the conversation with the
server in the transfers pane: what EFTP sends in gray, the server's
answers in black, errors in red. ^L again shows the transfers.

## Settings

Options > Settings (^,), in five parts. What each setting does is here;
Settings itself holds only the settings.

- **Transfers**: a file that is already there, keeping dates, a bell
  when a transfer of more than half a minute ends, the extensions sent
  as text (their line ends converted)
- **Names**: *Shorten long names to 8+3* is for TOS, which takes only
  such names: SCREENSHOT-1.PNG comes down as SCREEN~1.PNG. Switch it
  off with MiNT or MagiC and long names. *Lower-case names going up*:
  README.TXT goes to the server as readme.txt
- **Look**: *Use colors*, on screens with 16 colors or more, for the
  selection, the folders and the progress; hidden files; folders above
  files. Dialogs and buttons are in 3D wherever the AES draws 3D (TOS 4,
  MagiC, N.AES, XaAES), as every other program's are
- **Connection**: the time zone, how long to wait for the server (10
  to 600 seconds), and how often to keep the line open
- **Gateway**: *Direct connection: TLS on this Atari (68020 or better)*
  makes the FTPS connection on a TT, Falcon, CT60/CT63 or FireBee itself; it needs
  TLS.OVL and CACERT.PEM beside EFTP.PRG. *Check certificates on the
  DSP* lets a Falcon's DSP do that part of the work. *Through the
  Gateway*: the Gateway's address and port (2121). SFTP always goes
  through the Gateway, and FTPS too without a Direct connection; on the
  Gateway, `aera-gateway install ftp` sets it up

Options > Font picks the font for the lists in the family's Font
dialog: the font families on the left, the chosen one's styles and
sizes beside them, its kind and a sample below.
EFTP lays its lists out in even columns, so only the system font (in
two sizes) and the fixed-width GDOS fonts are listed. A vector font's
Hebrew letters come from the font through NVDI, or from the system
font when it has none. If the Hebrew in a bitmap font shows as other
letters, set HEBFONT= in EFTP.INF: 1 for fonts with ISO-8859-8
Hebrew, 2 for DOS 862, 0 for the Atari's own places.

**Options > Direct connection** switches it on and off, the
same as the check box in Settings > Gateway. **Options > Write a log**
switches the log on and off (`EFTP.LOG` beside EFTP.PRG, with the
passwords left out; at quit it names the four longest waits).

F10 switches to the Israeli keyboard for typing Hebrew names, in a
dialog too; while it is on, the letters ayin and bet show at the right
end of the toolbar (left of Stop) and of a dialog's title.

## Keys

| Key            | Does                                           |
|----------------|------------------------------------------------|
| ^K / ^D        | the Site Manager / disconnect                  |
| ^T             | upload or download what is selected            |
| Up, Down       | the file above or below (Shift: a page); in Transfers the row above or below (Shift: one more) |
| Clr/Home       | the first file (Shift: the last)               |
| Return         | open the folder, send the file                 |
| Backspace      | the folder up                                  |
| Tab            | the next pane                                  |
| ^N / ^E        | new folder / rename                            |
| Del            | delete; in Transfers: take the selected waiting rows out |
| ^I             | permissions                                    |
| ^A             | select all                                     |
| ^C             | copy the names of the files chosen             |
| ^C ^X ^V       | in a dialog: copy, cut, paste a field          |
| Left, Right    | in a dialog's field: move (Shift: start, end)  |
| ^R, Esc        | read the lists again                           |
| Undo           | in a dialog or an alert: Cancel                |
| Esc            | in a dialog: empty the field; no field: Cancel |
| Tab, Shift+Tab | in a dialog: the next or previous field or control, then the list |
| Space          | in a dialog: check the check box, open the choice, press the button with the ring |
| Arrows         | in a dialog: the next radio button; Up, Down the page or the site in a list, else the next control |
| Space          | select the file under the cursor and move on   |
| a letter       | to the name that starts with it                |
| Shift+click    | one more                                       |
| Control+click  | a range                                        |
| Insert         | the file's menu, as a right click on it         |
| ^L             | server messages / transfers                    |
| ^,             | Settings                                       |
| F10            | Hebrew keyboard                                |
| Help           | this guide, or the keys                        |
| ^Q, ^U         | quit (^U closes the window, EFTP's only one)  |

In a dialog a thin ring shows the control the keys act on, once a key
has moved it there; a click takes it away.

While EFTP waits for the server (connecting, a list, a transfer), Esc,
Undo or the Stop button stops it.

## When something goes wrong

- **"No network: EFTP needs STinG (or MiNTnet) to be loaded."**: start
  STinG (or MiNTnet) first, from the AUTO folder, and EFTP after it.
- **"Can't connect"**: is STinG (or MiNTnet) loaded and working? Try the
  server's IP address instead of its name. Check the port.
- **"The folder ... isn't there"**: the site's Server folder doesn't
  exist on the server (the server's own words follow); EFTP stays where
  the login starts. Correct it in Options > Sites.
- **"Can't log in"**: the user or password; many servers want
  anonymous logins only on some folders.
- **"Can't open the data connection"**: a firewall between you and the
  server blocks the extra connections FTP makes for every list and
  file. EFTP only connects out (passive mode); the server must allow
  that. Options > Write a log, then
  `EFTP.LOG` shows the conversation.
- **A transfer stays at 0%**: STinG's own settings (its TCP receive
  window and MTU).
- **Transfers are slow on a fast Atari**: STinG works the network
  every Delay milliseconds (STING.CPX; THREADING= in DEFAULT.CFG, 50
  as it comes). On a Falcon or TT set it to 10, the least, as STinG's
  own manual advises for fast machines. An ST is better at 25-50.
- **Downloads are slow, or slow down as they go**: STinG's TCP receive
  window can be too big for the network card. Some cards hold only
  a few full packets, so a big window lets the server send more at
  once than the card can keep: packets are lost, and the server
  waits before it sends them again. Try a window of about four
  packets (four times the MSS).
- **Not enough memory**: EFTP needs about 350 KB free when it starts,
  and about 140 KB more for a Direct connection (`TLS.OVL`); on a 1 MB
  machine leave out accessories you don't need. **"EFTP can't
  open its screen"** says the same of the VDI's memory, with how much
  was free: load fewer accessories, or add memory.
- **"... needs the Gateway"** or **"FTPS needs a Direct
  connection or the Gateway"**: the site is FTPS or SFTP;
  set up the Gateway (Settings > Gateway), or switch on a Direct
  connection for FTPS.
- **"TLS.OVL is missing"**, **"damaged"** or **"doesn't suit this
  program"**: copy `TLS.OVL` from the package for your Atari next to `EFTP.PRG`.
- **A certificate that "didn't check out"** (a Direct connection, or the Gateway's
  log): the Atari's clock, or a server whose certificate is made by its
  own authority (a NAS): through the Gateway, `--cafile` (AERA-Gateway's
  README).
- **"... is on the home network"** (through the Gateway): the Gateway doesn't go
  back into your home network unless it is installed with
  `--allow-local` (AERA-Gateway's README).
- **"... SSH key has changed"**: the server isn't the one the Gateway met the
  first time. If it was really reinstalled, remove its line from
  `/var/lib/eftpgate/known_hosts` on the Gateway.
- **A crash**: if EFTP itself goes wrong (what would be 2 to 8 bombs),
  it says so, writes what happened to `CRASH.LOG` next to `EFTP.PRG` and
  quits, leaving the Atari running. A crash in the system or a driver
  still gives the bombs; TOS keeps a record of them, and EFTP adds it to
  `CRASH.LOG` the next time it starts (and says so if the crash was in
  EFTP). After a crash EFTP offers, the next time it starts, to show
  what happened. Send `CRASH.LOG`, with `EFTP.LOG` if the log was on, to the author. Under MiNT or MagiC, which
  handle crashes themselves, there is no `CRASH.LOG`.

## EFTP.INF

The settings and sites are kept in `EFTP.INF`, a text file that explains
itself: each setting has a note above it saying what it is and what the
numbers mean, and an empty line after it. EFTP writes it again whenever settings change, with the
notes. Passwords are encrypted with `EFTP.KEY`; type one in plain text
in `PASS=` and EFTP encrypts it the next time it saves. Without
`EFTP.KEY` the passwords can't be read: type them again in Options > Sites.
When EFTP.KEY can't be written (a locked disk, a full one, a folder in its
place), the passwords go into EFTP.INF as they are, and EFTP says so once
each time it starts; once EFTP.KEY can be written, they are encrypted the
next time EFTP saves its settings.
