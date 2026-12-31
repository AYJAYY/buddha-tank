# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

A set of Angkor-inspired aquarium ornaments, generated entirely by Python as solid models and exported as STL for PETG printing on an AnkerMake M5C. `stl/` and `renders/` are generated output: change the scripts, never the STLs.

What every piece must satisfy: Khmer/Cambodian style, one colour, crisp flat faces (no noise or "3D scan" look), no supports inside or out, floods and sinks at 5-10% infill, fish openings either at least 24.5 mm or too small to enter. Files are final size, printed at 100%.

## Environment

Windows, with machine-specific paths. There are two interpreters:

- **Blender's bundled Python 3.10** builds and tests geometry: `C:\Program Files\Blender Foundation\Blender 3.4\3.4\python\bin\python.exe`
- **`blender -b --python ...`** renders: `C:\Program Files\Blender Foundation\Blender 3.4\blender.exe`. From Git Bash, add `</dev/null`.

`manifold3d` 4.0.0 lives in `scripts/vendor` (gitignored). After a fresh clone, install it with the bundled Python:

```
python -m pip install --target scripts\vendor manifold3d==4.0.0
```

`slicer.py` needs PrusaSlicer in `C:\Program Files\Prusa3D\PrusaSlicer` and reads the owner's presets from `%APPDATA%\eufyMake Studio Profile`. **Those presets are read only: never modify them.** Slices use a temporary copy.

## Commands

`python` below means the bundled Python. Pieces are numbered 1-19; 8, 11, 13, 17 and 18 produce several STLs, and 1, 14, 15 and 19 also produce a large copy (`01L_`, `14L_`, `15L_`, `19L_`).

```
python scripts/verify.py 3              # build piece 3, overwrite its STL, run every test
python scripts/verify.py 2 7            # several pieces, one after another
SIZE=small python scripts/verify.py 14   # only one size of 1, 14, 15 or 19 (small or large)
python scripts/pairs.py                 # large copies are still the same design as the small ones
python scripts/hang.py stl/X.stl        # layers that start in mid-air or step out too far
python scripts/floating.py stl/X.stl proper      # islands printed on nothing, read from the real toolpath (proper, works or buddha)
python scripts/where.py stl/X.stl 30 proper     # where the slicer adds support (threshold, preset)
python scripts/section.py 3 out.png 5 20 40     # cross-sections of piece 3 at those heights
python scripts/profile_time.py stl/X.stl        # print time by height and feature

blender -b --python scripts/look.py -- 02_ruined_gateway front back    # views: front back close low under
blender -b --python scripts/lineup.py -- catalogue     # or blend (aquarium_set.blend), or a tank layout named in layouts.py
blender -b --python scripts/badge.py -- catalogue     # badged JPG copies; no names means all
python scripts/layouts.py               # check that layout parts fit the tank and do not overlap
```

There is no separate build or lint step; `verify.py` is the build and the test suite. It takes seconds for simple pieces and several minutes for 1, 9, 10, 14 and 19. Pieces are independent, so run separate processes in parallel (about four at a time). **Large 1, 14 and 19 are the exception: run one at a time**, since each needs up to 7 GB or more. `DRAFT=_draft` makes a quick low-quality `lineup.py` render under that suffix. The full catalogue render takes around 10 minutes.

## Architecture

**Pipeline:** `temple.py`, `brick.py`, `rocks.py`, `buddha.py`, `bayon.py`, `working.py` (one function per design) → `solid.py` (shapes and hollowing) → `verify.py` (writes the STL and tests it) → `look.py` / `lineup.py` (renders from the STLs).

Each design function returns a list of `(name, solid, probes)`. The name's numeric prefix (`02_`, `08a_`) matters: `verify.py` uses it to choose test rules and `lineup.py` uses it to find files. Probes are `(label, point, axis)` openings to measure. A new design must be added to `verify.pieces()`, and to `NAMES`/`spots` in `lineup.py`.

**`solid.py`** wraps manifold3d with shared primitives (`stack`, `prism`, `along_x/y`), Khmer details (`arch`, `flame`, `relief`, `colonette`) and damage (`chip`, `ruin`). `S` and `SC` are the minimum printable slopes; use `SC` for anything that steps outward or has convex corners. `WALL = 0.84` is exactly two printed lines. By default, designs are drawn solid and then passed to `hollow()`; pieces 3, 4, 5, 12 and 13 shape their own cavities.

**`hollow()`** works from the top down in layers, opening chambers separated by thin partitions that reach the bed, then adds air and water slits. `_prune()` then goes from the bed up, removing slivers and anything unsupported. Things that are easy to break:

- The layer grid is 0.25 mm, offset by `LIFT`, so no 0.2 or 0.25 mm print layer crosses two steps or lands on a boundary.
- `rise` is the hidden ceiling slope. 2.5 is support-free even at a 55° threshold. 1.35 is much faster to print but only support-free at the owner's 30° threshold, and is used on the large pieces.
- `vent=False` (scatter, stupa, naga) means no slits: the user fills the piece by dunking it upside down.
- `shy` steers slits away from sloping surfaces and also relaxes the outer clean-up limit (rock pieces and the brick corner).
- Cut openings and tunnels **before** calling `hollow()`. Cutting afterwards leaves ragged partitions that need support.
- Pieces that shape their own cavities skip `_prune()`. `verify.py` alone does not catch thin shards that slice as floating bits: use `sturdy()` on broken masonry, `stout()` for posts between drain slits, `relief(..., full=True)` for small raised carvings, and check with `floating.py`.
- A large "clean-up touched N mm3 of outer wall" message means visible faces are probably being eaten away.

**Towers:** 3, 4 and 15 share `tower_body()` and the proportions at the top of `temple.py`. `open_tower()` swaps in larger ones while it builds. Its door height, eave and first roof tier have to line up, so re-check support after changing any of them.

**`buddha.py`** (piece 14) is the exception to flat-faced solids: smooth shapes sculpted as distance fields (negative inside), meshed on a grid, then passed to `hollow()`. `face()` is a relief in mm on the plain head, and the user approved it from the front, so change it with care. `printable()` works from the top down, adding material under anything that steps out too fast. The head is meshed separately on a finer grid. `python scripts/buddha.py out.stl [head] [draft] [hollow]` writes a quick version without testing it. Fix overhangs in the outer shape first (test the solid version with `where.py`), then the inside.

**`bayon.py`** (piece 16) is sculpted the same way, reusing `buddha.py`'s shapes and approved face, but computes one quarter and mirrors it. It is a centrepiece to be painted, so colour areas meet at steps or grooves (`AREAS`). `hollow()` shreds it into thousands of cells, so it has its own `chamber()`: one smooth cavity, with slots wide enough to survive an epoxy coat. `paint.py` renders the painted mock-up.

**Two sizes:** `solid.LARGE` holds the scale of each large centrepiece, and `sizes()` makes the design function build both from the same drawing, so one change alters both. Only the hollowing differs (chamber size, air slits, `underfill()`). After changing 1, 14, 15 or 19, rebuild both sizes and run `pairs.py`.

**Angkor Wat twice:** 1 (ruined) and 19 (pristine) share `_angkor_body()`, so a change to the drawing means rebuilding both. Their hollows differ, so each has its own small repairs, placed by hand for the current chambers: re-check them with `floating.py` after any change. 19 is not in the tank layouts or `aquarium_set.blend`, which is close to GitHub's size limit.

**Feet:** `foot()` keeps a flat ring inside the base of the open towers and the Bayon, because tall pieces with thin walls came off the bed. `verify.py` prints the bed contact and warns when it is low.

**`working.py`** (17 incense urn, 18 living stupa) makes parts that lock with a quarter turn. `STONE`, `HOSE`, `GAP` and `HOLE` are the fits; the owner's airstone is about 15 mm wide and 25-30 mm long, and it sets how small the urn can be. `K` and `KS` scale only the outside. The owner found the first versions, half as big again, too large. `dense()` cuts hairline splits into thick places so the slicer fills them solid and the part sinks; `solid.PLAIN` keeps the version without splits for measuring air. The stupa's cores can only be as wide as the dome's mouth (`MOUTH`), because the dome is lowered over them; `PROFILE` must also clear the dome all the way up. The mouth was widened from 38 to 40.5 mm by thinning the skirt to 1.26 mm, so current cores do not fit domes printed before that. Keep the base's lock, seat and `DECK` height as they are: the owner has printed an earlier base, and it must keep fitting. The three bars under the core run into the side walls on purpose; the owner asked for this, because they used to stand only on the thin `foot()` ring. The assembled heights and turn are in `PARTS` in `layouts.py`. The stupa's core is woven from one-line strands (`STRAND`, `PITCH`, `COURSE`, `PROFILE`), chosen by surface per volume both clean and with a 0.1-0.15 mm bacterial film; it replaced straight channels, which lose surface as the film grows. Courses stay aligned so 1 mm shafts run straight down: staggering them looks finer but clogs at 0.5 mm. The owner ranks surface and clogging above stringing. It is all short bridges, so `verify.py` tests 18c and 18d with its own `woven()` (support off, reach, floating islands, missing strands) instead of the overhang rules. `18d_stupa_foam_core` is an alternative to 18c with a pocket for a sponge (`FOAM`), open underneath; `pocket()` closes it one `PITCH` every second course, and a full strand may only start where the course below already has strand ends to carry it. It is left out of the catalogue, layouts and `PARTS`, since it cannot be seen from outside.

**`field.py`** is the old V2 voxel sculpting engine. `verify.py` uses its flooding and gap measurements, and `buddha.py` its mesher.

## Judging results

`verify.py` prints PASS or FAIL with support weight in the order proper@30 / proper@55 / works@30 / works@55 (`proper` = 0.2 mm preset, `works` = 0.25 mm). It requires no support, no shallow overhangs, one body, under 0.5 cm³ of trapped air, density of at least 1.1 and openings of at least 24.5 mm. Large pieces, zen towers, the Buddha, the Bayon tower, the urn and the stupa are judged on support at 30° only. `slicer.py` also knows the owner's `buddha` preset (BUDDHATANK), which `verify.py` does not run: check piece 14 with `floating.py` and `where.py` for it.

`14L_naga_buddha` fails on support (up to about 2.4 g inside, grown from a ledge of 0.04 mm²) and only just on density (1.09). The owner accepted it as "print with support off". Filling the ledges sealed its vents, so do not repeat that.

Two other known FAILs were accepted: `08c_carved_block` (density 1.07, plus 0.06 g of support at 55°) and `11b_naga_guardian` (0.06 g at 55°, none at 30°). `07_gallery_ruin` only just passes (1.10).

**Always look at front and back renders as well.** Passing pieces have still had torn backs, gaps and eaten faces that no test caught.

The lotus plinth (12) is modelled and printed upside down, and flipped for the catalogue and layouts. Only the stupa and naga have been physically printed, before they were enlarged (`STUPA`, `NAGA` in `temple.py`), because the naga's details were unreadable. The slits in the naga's hood are placed for its current scale. Keep small details bold. Also keep `README.md` and `PRINTING.md` in step with any change to sizes, times or instructions.
