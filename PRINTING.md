# Printing the Angkor aquarium set (V3)

Checked by slicing with copies of your two M5C PETG presets in PrusaSlicer. **Only the stupa and naga guardian have been printed so far**, at an earlier, smaller size. The naga's details were unreadable, so it is now 65% bigger, and the stupa 25% bigger. The new sizes have not been printed yet, so start with one small piece. The living stupa (18) has also been printed and its lock works, but not yet with its new dome and woven core. The pristine Angkor Wat (19) has not been printed yet either.

## Settings
| Setting | Value |
|---|---|
| Scale | **100%**. The files are already at the smaller size. Do not shrink them again |
| Supports | **Off**. The files contain no support material and need none. Ignore a stability warning on the large Naga Buddha: with supports on, a gram or two goes inside it, where it can never be removed. It has not been test printed |
| If you leave supports on | Keep the threshold at 30 degrees, as in your presets. At 55 degrees the slicer adds supports to most of the big pieces |
| Infill | Your usual 5-10% |
| Filament | Plain PETG, one colour. No glow, metal, wood or carbon fill |
| Orientation | As supplied. The lotus plinth prints upside down, open side up |
| Brim | 4-5 mm on 11a, 11b, the zen towers and the small 8 parts. **8 mm outer brim** on 03, 15, 16, 18b and all four large pieces. 18b needs it most: its bottom rim is only 1.3 mm wide |
| Tall pieces | Clean the plate first, print each one alone, and use a small Z lift (0.4 mm) with "avoid crossing walls" on, so the nozzle does not knock it loose |

The thin upright walls inside the hollow pieces are part of the model. Leave them in: they hold up the roof while printing and add weight.

## Pieces
| File | Size (mm) | Weight | ProperSpeeds, 0.2 mm | WORKS, 0.25 mm |
|---|---|---|---|---|
| 01_angkor_wat | 98 x 73 x 69 | 56 g | 4 h 50 m | 4 h 05 m |
| 02_ruined_gateway | 73 x 35 x 85 | 32 g | 2 h 45 m | 2 h 25 m |
| 03_tall_tower | 49 x 49 x 91 | 24 g | 2 h 25 m | 2 h |
| 04_collapsed_tower | 49 x 49 x 51 | 18 g | 1 h 30 m | 1 h 10 m |
| 05_brick_wall | 90 x 14 x 62 | 18 g | 1 h 35 m | 1 h 20 m |
| 06_brick_corner | 66 x 66 x 65 | 23 g | 2 h 15 m | 1 h 50 m |
| 07_gallery_ruin | 95 x 24 x 87 | 25 g | 2 h 10 m | 1 h 50 m |
| 08a-08f scatter, 6 parts | up to 58 long | 25 g total | 2 h 30 m total | 2 h 10 m total |
| 09_cave_temple | 103 x 67 x 60 | 55 g | 5 h 10 m | 4 h 15 m |
| 10_cliff_shrine | 85 x 62 x 74 | 41 g | 3 h 35 m | 3 h 05 m |
| 11a_stupa | 39 x 39 x 65 | 14 g | 1 h 25 m | 1 h 10 m |
| 11b_naga_guardian | 58 x 37 x 106 | 31 g | 2 h 45 m | 2 h 15 m |
| 12_lotus_plinth | 112 x 92 x 24 | 34 g | 2 h 30 m | 2 h 30 m |
| 13a_zen_tower_tall | 52 x 42 x 95 | 21 g | 1 h 47 m | 1 h 34 m |
| 13b_zen_tower_short | 52 x 42 x 64 | 16 g | 1 h 22 m | 1 h 12 m |
| 14_naga_buddha | 68 x 54 x 100 | 44 g | 4 h 10 m | 3 h 30 m |
| 15_open_tower | 65 x 65 x 127 | 48 g | 4 h 15 m | 3 h 40 m |
| 16_bayon_tower | 92 x 92 x 180 | 111 g | 10 h | 8 h 15 m |
| 17a_urn_bowl | 68 x 56 x 36 | 18 g | 1 h 35 m | 1 h 20 m |
| 17b_urn_lid | 51 x 51 x 48 | 14 g | 1 h 20 m | 1 h |
| 18a_stupa_base | 58 x 58 x 26 | 30 g | 2 h 55 m | 2 h 20 m |
| 18b_stupa_dome | 52 x 52 x 93 | 25 g | 2 h 20 m | 1 h 45 m |
| 18c_stupa_core | 40 x 40 x 66 | 26 g | 2 h 35 m | 2 h 05 m |
| 18d_stupa_foam_core (instead of 18c) | 40 x 40 x 66 | 22 g | 2 h 10 m | 1 h 45 m |
| 19_angkor_wat_pristine | 98 x 73 x 69 | 57 g | 4 h 55 m | 4 h 10 m |
| 01L_angkor_wat | 172 x 128 x 121 | 197 g | 16 h 10 m | 14 h |
| 14L_naga_buddha | 122 x 97 x 180 | 177 g | 15 h 20 m | 13 h 30 m |
| 15L_open_tower | 104 x 104 x 203 | 131 g | 11 h 15 m | 9 h 25 m |
| 19L_angkor_wat_pristine | 172 x 128 x 121 | 194 g | 15 h 35 m | 13 h 40 m |

Times are PrusaSlicer estimates; eufyMake Studio estimates longer for the large pieces: about 21 h each for 01L and 14L (19L will be close to 01L), and 13 h for 15L. It may also estimate longer for 18c: an earlier core came out at almost twice PrusaSlicer's time.

## Print order
1. **11a_stupa**: a test, under an hour and a half, of surface, strength and sinking.
2. **13b_zen_tower_short**: the roundest undersides in the set. If its undersides droop, slow down or cool more before printing 13a.
3. Everything else. Leave **14_naga_buddha** until those two look good: its face is only about 15 mm wide, so print quality shows. Slow outer walls and small perimeters help here.

## Filling with water
- **Scatter parts, stupa, naga:** open underneath. The naga also has four small slits in the back of its hood. Hold them **upside down under water**, let the air out, then turn them over while still under water.
- **Other hollow pieces:** clear any strings from the narrow slits with a toothpick, then lower slowly and tilt until the bubbles stop.
- **Naga Buddha:** its slits are low on the serpent base and around the back. Tilt it backwards and forwards until the bubbles stop.
- **Large Naga Buddha:** as the small one, plus a small slit on each forearm and one knee. They let the last air out, so keep them clear.
- **Bayon tower:** one large chamber, open underneath, with an air slot at the back of the crown and slots in the foot. Keep them clear of epoxy.
- **Large pieces:** they hold a lot of water. Lower them slowly, tilt until the bubbles stop, and lift them out slowly so they can drain.
- **Urn and stupa:** fill the parts under water before locking them together.
- Calculated weight is 7-25% above water when filled, so they sink but are light. Bury the bottom 5-10 mm of the larger pieces in the substrate. The plinth and scatter parts can sit on top.

## Incense urn (17): airstone holder
Made for a small cylinder airstone, about 15 mm wide and 25-30 mm long, on ordinary 6 mm air hose. Measure yours first: the pocket is 16 mm wide and 34 mm long.

1. Lay the stone on its side in the cradle, with the hose leaving through the slot at the back.
2. Lower the lid with its three lugs in the grooves, then turn it anticlockwise about an eighth of a turn or less until it stops. It should turn by hand. Sand the lugs lightly if it is tight; do not force it.
3. Bury the feet about 5 mm in the gravel, hose and all. This also closes most of the hose slot, the only opening wider than 4 mm.
4. **Keep the air pump above the water line, or fit a check valve.** Otherwise water can siphon back down the hose if the power fails.
5. Start with gentle air and turn it up slowly.

## Living stupa (18): a home for filter bacteria
![The core inside the stupa, cut open](renders/18_living_stupa_inside.png)

The removable core is a block woven from single printed lines, with about 1,500 cm2 (1.6 square feet) of surface, in a shape that fills the dome. It is 39.8 mm wide, where the previous woven core was 36.8 mm and had 1,300 cm2.

**Already printed a stupa? Print the new dome (18b) as well as the core.** The new cores are too wide to pass through the mouth of the old dome, which was 38 mm; the new mouth is 40.5 mm. A base (18a) you have already printed still fits, because the lock is unchanged. The current base is stronger: the three bars under the core now run into the side walls, where they used to stand only on the thin floor ring. The older, narrower cores also fit the new dome.

The new dome looks the same outside, but its skirt is thinner: 1.3 mm instead of 2.5. Print it with the 8 mm outer brim, and turn it by the body, not by squeezing the skirt.

Bacteria that turn fish waste into less harmful nitrate settle on the core.

- **Open on all sides.** Water can enter from the sides, below and above. Straight 1.1 mm shafts run from top to bottom, so fine debris can fall through.
- **Keeps working as it grows.** By calculation, with a typical 0.1-0.15 mm film of bacteria it has nearly twice the surface of the tunnel core. If the film gets as thick as 0.25 mm the side windows (0.5 mm high) close and that advantage is gone, so rinse it before it looks slimy or blocked.

**Print settings for the core (18c):** supports **off**, thin wall detection **on** (or the Arachne wall generator), plain PETG, 5 mm outer brim. Use 0.25 or 0.2 mm layers. The strands are 0.42 mm, a single printed line, and may vanish in slicers without those settings. Every strand is a chain of 1.1 mm bridges, so the slicer warns about "loose extrusions" and "collapsing overhang": that is expected. Use dry filament and good retraction, because strings would block the shafts. To check your settings first, print only the bottom 10 mm and hold it up to a light: you should see through it.

1. Stand the core on the bars inside the base, lower the dome over it and lock it the same way as the urn's lid.
2. Place it where the filter's current passes. It is too small to hold an airstone, but one bubbling nearby helps keep water moving. Set it down with the lattice in the base clear of the gravel.
3. Allow several weeks for bacteria to grow.
4. Check it every few weeks. To clean it, swish the core or squirt it from above in **old tank water**. Tap water can kill the bacteria.

Coarse aquarium sponge cut to 40 mm across and 54 mm tall also fits, if you would rather not print a core.

### Foam core (18d): the same core with room for a piece of sponge
![The foam core inside the stupa, cut open](renders/18_living_stupa_foam_inside.png)

Print **either** 18c or 18d. The outside is identical, so 18d fits the same base and the same new dome.

- **Sponge:** cut a block **18 x 18 x 45 mm** (about 0.7 x 0.7 x 1.75 inches) from coarse aquarium sponge, 20-30 ppi. The pocket is 17.6 mm wide, so it grips lightly. Do not use household sponge, which may contain chemicals.
- **Fitting it:** push the sponge in from underneath until it is level with the bottom, then stand the core on the bars in the base. The bars keep it in, and the weave closes over the top.
- **Why choose it:** a piece cut from a sponge already running in a healthy tank brings its bacteria with it. Move it wet, in tank water. You can also lift it out to rinse or replace.
- **What you give up:** the printed surface is about 1,200 cm2 instead of 1,500, and coarse sponge does not make up all of the difference. If you have no use for the sponge, print 18c.
- **Printing:** use the same settings as 18c, including the test of the bottom 10 mm. Check that the sponge slides into that test piece. The new part is the stepped roof inside, 45-50 mm up, where strands reach out up to 1.4 mm; stray strings there will not matter.
- **Not test printed yet.**

It adds to your filter and does not replace it: with no pump, how much it does depends on the current around it. The stupa's lock has been printed and works. The urn, the woven cores and the new dome have not been printed yet, so check that the urn's lid locks and the parts sink before relying on them.

## Painting the Bayon tower
See [renders/PAINTING.md](renders/PAINTING.md) for colours, order, sealing and the checks to make before it goes in the tank.

## Before it goes in with fish
1. Remove strings and sand anything sharp, especially broken tips. Run a cotton ball over it: if it snags, a fin can too.
2. Rinse in warm water without soap, then check that it sinks in a bucket.
3. Put your statue, or the Naga Buddha, on the plinth outside the tank first and leave it overnight. Its load strength has not been tested.
4. Soak for several days, changing the water. Do not use it if the water smells, clouds or colours.
5. No filament is guaranteed aquarium-safe. Ask the maker about additives and watch the fish after adding a piece.
