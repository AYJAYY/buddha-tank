# Buddha Tank

Cambodian-inspired temple ruins for a small aquarium: 16 designs in 23 STL files, made to print in PETG without supports.

![All 16 designs](renders/catalogue_small.jpg)

> **Status:** sliced and checked. Only the stupa and naga guardian have been printed so far, at an earlier, smaller size; both were then enlarged so their details read better. Start with the stupa.

## The set

| # | Design | Size (mm) | Print time* |
|---|---|---|---|
| 1 | [Angkor Wat](stl/01_angkor_wat.stl) | 98 x 73 x 69 | 4 h 50 m |
| 2 | [Ruined gateway](stl/02_ruined_gateway.stl) | 73 x 35 x 85 | 2 h 45 m |
| 3 | [Tall tower](stl/03_tall_tower.stl) | 49 x 49 x 91 | 2 h 25 m |
| 4 | [Collapsed tower](stl/04_collapsed_tower.stl) | 49 x 49 x 51 | 1 h 30 m |
| 5 | [Brick temple wall](stl/05_brick_wall.stl) | 90 x 14 x 62 | 1 h 35 m |
| 6 | [Brick corner](stl/06_brick_corner.stl) | 66 x 66 x 65 | 2 h 15 m |
| 7 | [Gallery ruin](stl/07_gallery_ruin.stl) | 95 x 24 x 87 | 2 h 10 m |
| 8 | Scatter, 6 parts (`stl/08a` to `08f`) | up to 58 long | 2 h 30 m total |
| 9 | [Cave temple](stl/09_cave_temple.stl) | 103 x 67 x 60 | 5 h 10 m |
| 10 | [Cliff shrine](stl/10_cliff_shrine.stl) | 85 x 62 x 74 | 3 h 35 m |
| 11 | [Stupa](stl/11a_stupa.stl) | 39 x 39 x 65 | 1 h 25 m |
| | [Naga guardian](stl/11b_naga_guardian.stl) | 58 x 37 x 106 | 2 h 45 m |
| 12 | [Lotus plinth](stl/12_lotus_plinth.stl), a base for your own statue | 112 x 92 x 24 | 2 h 30 m |
| 13 | Zen rock towers: [tall](stl/13a_zen_tower_tall.stl) | 52 x 42 x 95 | 1 h 47 m |
| | Zen rock towers: [short](stl/13b_zen_tower_short.stl) | 52 x 42 x 64 | 1 h 22 m |
| 14 | [Naga Buddha](stl/14_naga_buddha.stl), seated on the coiled serpent under its seven-headed hood | 68 x 54 x 100 | 4 h 10 m |
| 15 | [Open tower](stl/15_open_tower.stl), with 38 mm doorways on all four sides for larger fish | 65 x 65 x 127 | 4 h 5 m |
| 16 | [Bayon face tower](stl/16_bayon_tower.stl), a four-faced centrepiece made to be painted ([painting notes](renders/PAINTING.md)) | 92 x 92 x 180 | 9 h 50 m |

*PrusaSlicer estimates for an AnkerMake M5C at 0.2 mm layers.

## Printing

- **Material:** plain PETG, one colour
- **Scale:** 100%
- **Supports:** off
- **Infill:** 5-10%
- **Orientation:** as supplied. The lotus plinth prints upside down

The thin walls inside the hollow pieces are part of the model, not supports. Leave them in.

See **[PRINTING.md](PRINTING.md)** for weights, print order and full instructions.

## Using them in an aquarium

- Tilt each piece under water until the bubbles stop. Hold the scatter parts, stupa and naga upside down to fill them.
- The pieces are light in water, so test that they sink in a bucket and bury the bases of the larger ones slightly.
- Remove strings and sharp edges, then rinse and soak before use.
- No filament is guaranteed aquarium-safe. Check with the maker.

## Example layouts

Rendered from the STL files at true scale, so the spacing is realistic. All but the last are a 14.5 inch cube tank.

**Bayon tower:** the four-faced tower as the centrepiece

![Bayon tower layout](renders/layout_bayon_tower.png)

**Naga Buddha:** the Buddha on the lotus plinth as the centrepiece

![Naga Buddha layout](renders/layout_naga_buddha.png)

**Lost city:** every part except the Bayon tower in one tank, with Angkor Wat on the lotus plinth

![Lost city layout](renders/layout_lost_city.png)

| Angkor avenue | Sunken canyon |
|---|---|
| ![Angkor avenue layout](renders/layout_angkor_avenue.png) | ![Sunken canyon layout](renders/layout_sunken_canyon.png) |
| **Ruined quarter** | **Zen shrine** |
| ![Ruined quarter layout](renders/layout_ruined_quarter.png) | ![Zen shrine layout](renders/layout_zen_shrine.png) |

**Long tank:** every part in a 20 gallon long (30 x 12 x 12 inches)

![Long tank layout](renders/layout_long_tank.png)

## What's in the repo

| Path | Contents |
|---|---|
| `stl/` | Print-ready models |
| `renders/` | Catalogue, layouts, and front and back views of each piece |
| `aquarium_set.blend` | Blender scene with the whole set |
| `scripts/` | Python scripts that generate, test and render the models. Setup is in [scripts/README.txt](scripts/README.txt) |
