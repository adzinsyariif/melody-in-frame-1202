# Melody in Frame — zynn.ai, Melody No. 854

[![make.fun bounty](https://make.fun/badge/u-akun-cuan-melody-in-frame-show-your-symphony-de85daa2.svg)](https://make.fun/bounty/u-akun-cuan-melody-in-frame-show-your-symphony-de85daa2)
[![rank](https://make.fun/badge/u-akun-cuan-melody-in-frame-show-your-symphony-de85daa2/adzinsyariif/melody-in-frame-1202/rank.svg)](https://make.fun/bounty/u-akun-cuan-melody-in-frame-show-your-symphony-de85daa2)
[![reward](https://make.fun/badge/u-akun-cuan-melody-in-frame-show-your-symphony-de85daa2/adzinsyariif/melody-in-frame-1202/reward.svg)](https://make.fun/bounty/u-akun-cuan-melody-in-frame-show-your-symphony-de85daa2)

An entry for the make.fun bounty **"Melody in Frame: Show Your SYMPHONY
Prelude Notes"**. The entrant is **zynn.ai**, whose SYMPHONY Prelude Pass
is **No. 854**. Their personal eight-note melody is:

**G4 · A5 · C5 · C5 · C4 · C4 · E4 · E4**
(1, ½, 1, ½, 1, 1, 1, ½ beats)

## What the program does

`main.py` renders the "Your Melody" card from scratch and writes it to
`entry.png` in the output directory (`MAKEFUN_OUTPUT_DIR`, falling back to
`/output`). The sandbox image is `python:3.13-slim` — standard library
only — so the renderer is built from first principles:

- a supersampled (3×) RGB rasterizer with scanline fills, rotated-ellipse
  noteheads, thick stroked polylines and polygon flags;
- a hand-authored geometric stroke font (capitals, lowercase, digits and
  punctuation as polyline glyphs);
- a Catmull-Rom spline for the treble clef's flowing stroke;
- a manual PNG encoder (`zlib` + `struct`), no third-party packages.

The card itself is a concert-programme style presentation: the eight notes
sit on a treble staff at their true relative pitches (ledger lines where
needed), half-beat notes are flagged and tinted gold, and every note is
labelled with its name and duration. The melody number and owner name are
set large so they read at a glance.

Output: PNG, 1024×1024 px, ~42 KB — inside the gate's caps (≤1024×1024,
≤1 MiB). Rendering is deterministic: the same bytes come out on every run.

## Run it locally

```bash
mkdir -p out && MAKEFUN_OUTPUT_DIR=out python3 main.py
# writes out/entry.png
```
