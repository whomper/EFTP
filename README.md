# EFTP

<img src="docs/icon.png" width="96" align="right" alt="EFTP icon: two folders, a gold one for this Atari and a blue one for the server, with a blue arrow going up to the server and a green one coming down">

**Move files between your Atari and the world.**

EFTP moves files and whole folders between your Atari and FTP servers, NAS boxes and other computers,
by FTP, FTPS or SFTP, straight from the Atari or through the AERA Gateway. Drag files across, and they
join a queue of transfers that runs while you keep browsing both sides.

**Runs on** any ST, STE, TT or Falcon (a DFB1 too), the CT60/CT63 and the FireBee, with TOS 1.04 or newer,
EmuTOS, MagiC or MiNT, in 640×200 or larger, with about 350 KB free, and STinG, STiK, MiNTnet or MagiC-Net.

**Highlights**

- **Today's secure servers, from an Atari.** FTPS and SFTP through the AERA Gateway from any Atari; a TT,
  Falcon or FireBee makes FTPS itself, the Falcon doing the encryption's heavy sums on its DSP.
- **Whole folders, both ways.** Drag a folder of demos across; EFTP lists every file in it first, so the
  count and the time left are right from the start.
- **Keep working while it copies.** Browse both sides, add files to the running transfer, take waiting
  ones out of the queue.
- **Straight into the Library.** Download to Library puts a file of the server's into the AERA Library on
  the Gateway, through the family Save dialog.
- **It picks up where it stopped.** After Stop or a dropped line, Retry sends only what is missing, and
  EFTP connects again by itself if the connection goes mid-file.
- **Files land right on TOS.** `screenshot-001.png` comes down as `SCREEN~1.PNG`, the same name every
  time, with its date in your time zone; texts get the Atari's line ends. Under MiNT or MagiC, long names
  stay long.
- **It never fills your disk by surprise.** Before a download starts, EFTP adds up what it needs and asks
  if it won't fit.
- **One program for every Atari.** About 290 KB, from a 1 MB ST with STinG to a CT60, with a package
  built for the FireBee's ColdFire.
- **It fits your desktop.** Drop files on it from Thing, jinnee or Gemini; keep your sites in the Site
  Manager with encrypted passwords.

![EFTP on a Falcon in 640x480 with 256 colours: the Atari's files on the left, the server's on the right, a folder sent each way and a download under way below](docs/screenshot.png)

## Getting started

Download the **[latest release](https://github.com/whomper/EFTP/releases/latest)**. There are two packages with the
same file names in them: `eftp-x.y.zip` for the ST, STE, TT, Falcon and CT60/CT63, and `eftp-x.y-firebee.zip` for the
FireBee.

| File | What it is |
|---|---|
| `EFTP.PRG` | the program |
| `EFTP.HYP` | the guide, for EHypView or ST-Guide (the Help key) |
| `TLS.OVL`, `CACERT.PEM`, `ROOTS.DAT` | FTPS made by a TT, Falcon or FireBee itself (a Direct connection) |
| `TLS060.OVL` | the same TLS built for the 68060 of a CT60/CT63 (in the standard package) |
| `EFTPLIB.OVL` | Download to Library: the Library in the Save dialog (needs the Gateway; not on a 1 MB ST) |
| `ICONS\EFTP.RSC`, `EFTPNV.RSC`, `EFTP.ICN`, `EFTPMK.ICN` | the desktop icon (`EFTPNV.RSC` under NVDI's own palette) |

1. Copy `EFTP.PRG` and `EFTP.HYP` into a folder of their own (`EFTPLIB.OVL` for Download to Library); on a TT, Falcon, CT60/CT63 or FireBee, the TLS files too.
2. Load STinG, or run MiNT with MiNTnet.
3. Start EFTP, choose **Options > Sites** (^K), make a site and press **Connect**.
4. Press **Help** for the guide.

Under TOS, use `FOLDR100.PRG` ([why](docs/GUIDE.md#what-you-need)), and set STinG's Delay for the machine
([how](docs/GUIDE.md#when-something-goes-wrong)).

## How it reaches the servers

Plain FTP goes straight from the Atari to the server. For FTPS and SFTP, EFTP can go through the
[AERA Gateway](https://github.com/whomper/AERA-Gateway) on your home network: the Atari speaks plain FTP to
the Gateway, and the Gateway speaks FTPS or SFTP to the server. A TT, Falcon, CT60/CT63 or FireBee can make an FTPS
connection itself (a Direct connection), so the Gateway is optional there. An ST needs the Gateway for FTPS,
and every Atari needs it for SFTP. You choose either way in **Settings > Gateway**. How to set up the Gateway
is in its [README](https://github.com/whomper/AERA-Gateway#readme).

## Building

```sh
sudo apt install gcc-m68k-linux-gnu python3 zip   # no MiNTLib needed
make                         # binary/EFTP.PRG, the FireBee build (eftpfb.prg) and their files
make help HCP=/path/to/hcp   # binary/EFTP.HYP
make dist                    # a release's files and the zips
```

More in [docs/DEVELOPING.md](docs/DEVELOPING.md).

## Source

```
src/      the FTP core
ui/       the GEM program
common/   the family's shared code
tests/    the tests
```

The rest: [docs/DEVELOPING.md](docs/DEVELOPING.md#source).

## Tests

EFTP is tested on a real Falcon and in daily use there, and on the family's emulated machines: the ST, STE, TT,
FireBee and a 68060 in Hatari, and MiNT with XaAES on a graphics card's screen in ARAnyM. `make test` runs the
core's tests; the rest, and the emulated rigs, are in [docs/DEVELOPING.md](docs/DEVELOPING.md#tests).

## Licence

GPL version 2 or later, without any warranty ([COPYING](COPYING)). Copyright (C) 2026 AERA | Erez Yaary.
It includes [BearSSL](common/third_party/bearssl) (MIT) and Mozilla's root certificates (MPL 2.0);
the AERA Gateway uses [paramiko](https://www.paramiko.org/) (LGPL 2.1).

---

Part of **AERA** for Atari: [ECal](https://github.com/whomper/ECal) · [EContact](https://github.com/whomper/EContact) · [EMail](https://github.com/whomper/EMail) · [EFTP](https://github.com/whomper/EFTP) · [EHypView](https://github.com/whomper/EHypView) · [ClaudeST](https://github.com/whomper/ClaudeST) · [EWeb](https://github.com/whomper/EWeb) · [EUpdate](https://github.com/whomper/EUpdate) · [EPDF](https://github.com/whomper/EPDF) · [EBackup](https://github.com/whomper/EBackup) · [EPlay](https://github.com/whomper/EPlay) · [EVideo](https://github.com/whomper/EVideo) · 8-bit: [EDOS](https://github.com/whomper/EDOS) · [EFTP_XL](https://github.com/whomper/EFTP_XL) · Gateway: [AERA-Gateway](https://github.com/whomper/AERA-Gateway)
