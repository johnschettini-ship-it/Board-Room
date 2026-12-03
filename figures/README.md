# Crew figures (trial build)

3D-printable figures of the six crew members (Zorya, Qix, Lumi, Brix, Vex, Pip), made from the same 13 × 20 pixel sprites the office draws. **Status: a throwaway trial build (spike) for choosing a style. No style is chosen yet.**

This folder is not part of the mod: the office never loads it.

## Two styles

| | A: pixel figure | B: rounded toy |
|---|---|---|
| How it is made | Each pixel is a 2.5 mm cube. Each row of the body rounds off in depth, so the body is chunky, not a flat slab. | Style A's mesh, subdivided twice and smoothed (Taubin, 14 passes). Each face keeps its cube's colour, so eyes stay sharp. The base stays flat. |
| Zorya STL | `out/zorya-A-pixel.stl`: 1 watertight shell, 1,924 faces, 15.2 cm³ | `out/zorya-B-smooth.stl`: 2 watertight shells (figure and base, touching at the feet), 21,700 faces, 14.9 cm³ |
| Size | 32.5 × 22.5 × 50 mm | 32.5 × 22.5 × 49.6 mm |

Both stand on a 5 mm base (13 × 9 cubes).

## Sketches

- `out/lineup-A-vs-B.png`: all six at a ¾ view. Style A is on top, B below.
- `out/turnaround-A-zorya.png` and `out/turnaround-B-zorya.png`: Zorya from the front, ¾, side and back.

## How the sprite becomes a figure (make_figures.py)

1. **Outline.** The sprites' dark outline (`#141826`) is a 2D drawing device. In 3D it takes the colour of the part it borders. A slightly darker rim stays on the front face only. Dark pixels inside the body are the pupils, so they stay dark.
2. **Body and other parts.** The body's own shape comes from the office's `SPR.down` map (drawn at sprite offset 1, 3). The body and the other parts (hats, arms, ear cups, feet) are rounded separately, so the arms don't make the body deeper.
3. **Depth.** Each horizontal run of pixels rounds off in depth like an ellipse: half-depth = round(0.82 × r × √(1 − t²)), capped at 5 cubes. So the body is 9 cubes deep at the centre. Arms, ear cups and feet get at least 3 cubes of depth; antennae stay 1 cube.
4. **Colour.** The face, belly and blush are on the front only. The body colour wraps around the sides and back. Hats, feet and arms keep their own colour all round. The dark bottom row stays dark.
5. **Base.** The figure starts at its lowest opaque row, directly on the base.

## Run it

From the repository root:

```bash
npx tsx figures/dump-sprites.ts
```

```bash
python3 -m venv .venv-figures && .venv-figures/bin/pip install -r figures/requirements.txt
```

```bash
.venv-figures/bin/python figures/make_figures.py
```

The first command writes `out/crew.json` from the office's own sprites. The last command writes everything else in `out/`. A run takes about a minute; most of it is the rendering. The output is deterministic: the same inputs give the same files.

## Known limits (still to do)

- **One colour only.** The STLs carry no colour. Multi-colour printing needs one STL per colour, all on the same origin; the slicer then loads them as parts of one object. Not built yet.
- **No name on the base yet.** Planned: the name embossed in the office's pixel font.
- **Crew only.** The five model aliens (Fable, Opus, Sonnet, Haiku, other) are not exported. The office has no sprite export for them yet (`crewSprite` covers the crew only).
- **STLs for Zorya only.** The other five appear in the sketches only.
- **Not test-printed.** Style A's hat brims overhang one cube (2.5 mm), and the feet and antennae are one cube thick. I expect them to print without supports on an FDM printer, but nobody has confirmed that by printing.
- **Overlap in B.** Style B's figure and base are two closed shells that overlap at the feet. Slicers merge them; a strict mesh tool may want them merged first.
- **Sketch renderer.** The renderer is home-made: an orthographic view, a depth buffer, one light and outline edges. The pictures are for judging the shape, not for marketing.

## For a reviewer

Please check:
1. Do the two styles match the sprites: colours, eyes, hats, arms, feet?
2. Are the STLs printable: watertight, sensible thickness, sitting flat on the base?
3. Does the depth rule produce sensible side views for every crew member? Only Zorya has a side-view sheet so far.
