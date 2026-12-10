# Where 2.23 stands (10 Dec 2026)

Candidate: 168c83f54 on main (all work is on main; this branch only adds this file).

## Done
- Fault found by the gate: a key held during a run (Ctrl+T repeating) nested ui_poll until the 24 KB stack ran
  over gem.c's aespb; TOS ended EFTP with "Illegal AES function call" (2.19-2.22, ST and Falcon). Fixed in
  d19807761 (in_event guard), 168c83f54 (ui_poll still gives the AES a timer-only turn). Case: hold_test.py.
- Pairs vs 2.22 on 168c83f54 (timed build cand223c): Falcon-4:256 NVDI, Falcon-4:16 (3 pairs: "to a folder by its
  letter" flagged in the first only), ST:mono: no row slower beyond 5 ms.
- Gate on 168c83f54 (three lanes, 70 rows): all rc=0 except
  - scroll_test Falcon-4:256 NVDI: 1 failed (4 of 5 short clicks while running); confirming boot 0 failed.
  - run_test ST-1: 4 failed: the rig loses keys on the serial stand-in at step 4 (2.22's program does too).
- XaAES falcon, tt, ct60, ext2: passed. Row 5 ARAnyM: 24 and 16 bits passed; 32 bits "no ARAnyM window"
  twice under load (EFTP started both times): run 32 bits again with nothing else running.
- Rules 1.5/1.6/1.7 reported to the hub (shots 17766466b awaiting approval).

## Next
1. Row 5 at 32 bits alone (common/tests/aranym/run.py ... --depth 32).
2. Send the hub the candidate: 168c83f54, the results above, fix (b) dropped (hub's figures), gateway 1.89 whole
   subtree in make itest and the rigs, backlog empty, left-out list none.
3. After go: tools/bump.py 2.23, release workflow with notes (draft below), tick section 8's TLS060 row,
   clear CLAUDE.md's "next release carries".
4. Showcase retake (hub, 10 Dec 2026; not started): the shot's 7-19 KB/s is the emulator's; a real Falcon does
   about 185 KB/s. Make the rig's rows, bar and time left read 150-190 KB/s honestly, by the rig's network and
   server timing (never by editing EFTP's text or the picture); if Hatari can't, say so and propose another
   honest way (e.g. a big file whose progress reads in MB). Push to `shots`.

## Notes draft
A key held down while files are transferring no longer ends EFTP. Holding Ctrl+T (Transfer) during a transfer,
so that it repeated, could end EFTP with "Illegal AES function call", on an ST and a Falcon alike; 2.19 to 2.22
have this fault. Each key is now handled in full before the next one is taken.

The standard package now also has TLS060.OVL, TLS.OVL built for the 68060 of a CT60 or CT63; EFTP loads it on
such a machine when it is next to EFTP.PRG.

Also in this release: the shared AERA code brought up to date and gateway/ 1.89.
