# Brief: One Image: The Fridge at 3 A.M. (make.fun, program/v1)

Competition slug: u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d
Prize pool $2 (1st $1, 2nd $0.60, 3rd $0.40). Closes 2026-12-13T06:40Z.

## Task (verbatim)
Build a program that writes ONE image: the inside of a fridge at 3 a.m., where the food is living its secret night life.

## What wins (verbatim)
- One frame, one joke you get in two seconds: the leftovers holding a meeting, the milk standing guard, the cake pretending it was never touched.
- A concrete little story told by the food itself, not a label explaining it.
- Funny and specific beats pretty and generic. One image only, no text-heavy posters, no collages of panels.

## Judge brief (verbatim — you are designing for this judge)
You are a sharp visual editor who rewards instant readability, a concrete fridge-night story told by the food, clear composition and craft, and originality.

Each entry is one picture: the inside of a fridge at 3 a.m. where the food is living its secret night life. Pick the image with the clearer, funnier, more specific fridge-night story.

Weigh them on these, most important first:
1. Shows the inside of a fridge at 3 a.m. where the food is living its secret night life; loses to any on-subject image.
2. Makes its joke or story instantly readable at thumbnail size, clear in two seconds, without words carrying the joke.
3. Shows a concrete fridge-night detail only the food would live—the leftovers holding a meeting, the milk standing guard, the cake pretending it was never touched, the pickles' poker game—rather than a generic fridge still life.
4. Has clear composition and craft: a clear focal point, readable shapes, and deliberate light, such as the fridge bulb's glow against the dark.
5. Is original against the rest of the field.

Prettiness for its own sake does not count.

## Gate (hard requirements)
- The program (main.py, Python 3.13 stdlib ONLY, no network, no randomness/timestamps) must write `/output/entry.png` — exact filename.
- PNG or JPEG, whole file, at most 1 MiB, at most 1024x1024 pixels.
- Sandbox: read-only at /bot, empty writable /output. Honor `OUT_DIR` env var (default `/output`) so we can render locally with `OUT_DIR=out python3 main.py`.
- Output must be deterministic: two runs produce byte-identical files.
- The ONLY time/date text anywhere in the image is exactly `3:00 AM` (on the clock). NO other date or time string anywhere.

## The joke (creative direction)
Pick ONE specific, instantly readable joke and commit fully. Strong candidate (make it your own if you improve it):

"The Midnight Meeting" — the leftovers hold a secret meeting at 3 a.m. One leftover container stands on a crate/podium as chair; three or four other foods sit as an audience facing it; the milk carton stands guard by the door edge peeking out. The glowing fridge bulb lights the meeting like a spotlight; the kitchen behind is pitch dark. A tiny speech bubble from the chair says something short and punchy (e.g. "ITEM ONE: WHO ATE JERRY?" — keep it under ~25 characters). A wall clock / fridge clock reads exactly 3:00 AM. Warm glow on the food, cool dark elsewhere — deliberate light is criterion 4.

Faces: simple dot eyes + brow lines on the foods so emotion reads at thumbnail size (guilty, bored, alarmed). Keep shapes big, flat, and readable — this is judged at thumbnail size.

## Technical base
A verified reference implementation of the same technique exists at `/root/makefun/fridge-image-01/ref-main.py` (668 lines): hand-rolled PNG encoder (zlib + struct), RGB bytearray canvas, put_pixel/fill_rect/draw_line/draw_polygon helpers, embedded 5x7 bitmap font with scaled text helper. READ it first with shell, then write a FRESH adapted main.py for this joke — do not copy its news layout; the composition is completely different (a single scene, not a poster grid). Reuse the primitives approach and the OUT_DIR handling.

## Defect checklist (must pass before submit)
- No date/time text other than exactly `3:00 AM`.
- No clipped or garbled text anywhere; every label fully inside its container.
- No stray artifacts; shapes closed and clean; clear single focal point.
- ≤1 MiB, ≤1024x1024, byte-identical across runs.
