# Trireme

An Athenian trireme of the 5th century BC after *Olympias*, the reconstruction by J. S. Morrison, John Coates and Boris Rankov that the Hellenic Navy keeps. `tools/models3d/studio/galleys.py`, `trireme()`.

![Photographs above, the model below, its triangles](../../screenshots/units-naval/trireme-sheet.jpg)

| | Before | Now |
|---|---|---|
| Lying, zoom 7 | ![](../../screenshots/units-naval/before-idle-7-trireme.gif) | ![](../../screenshots/units-naval/idle-7-trireme.gif) |
| Under way, zoom 7 | ![](../../screenshots/units-naval/before-move-7-trireme.gif) | ![](../../screenshots/units-naval/move-7-trireme.gif) |
| Ramming a pirate galley, zoom 7 | ![](../../screenshots/units-naval/before-fight-7-ram.gif) | ![](../../screenshots/units-naval/fight-7-ram.gif) |
True pixels of an iPhone 16 Pro. All five together at the closest zoom of today (3.5) and the usual one (1.2): [README](README.md).

## Measures

| | Real | Model |
|---|---|---|
| Length with ram, over outriggers | 36.9 m Q, 5.45 m Q | 36.6, 5.4 |
| Main mast, where and how high | 0.56 of the length from the stern, 12.1 m M | 0.54, 12.2 m |
| Boat mast, leaning ahead | 0.77, top 8.0 m M | 0.76, 7.9 m |
| Main sail, boat sail | 95 m² Q, about 12 x 8 m; 24 to 26 m² Q | 12.0 x 7.3, 6.3 x 3.7 m |
| Oars | 170: 31, 27 and 27 a side, 4.2 m Q, M | the same |
| From oar to oar | 0.888 m | 0.80 m |
| Angle down to the water, top to bottom row | 29, 25, 14 degrees M | 38, 23, 11 |
| Crew on deck | 10 hoplites, 4 archers, sailors Q | 9 hoplites, a helmsman, an officer, 2 sailors |
| Stroke | up to 48 a minute Q, all rows together | together, by the way covered; 90 a minute at most, as she crosses a tile in less than a second |

Marks: **M** measured on a picture or plan, **Q** quoted (read as extracts of web searches, the pages themselves were refused by the network), **E** estimated.

## Pictures

| Picture | Author, licence | What was taken from it |
|---|---|---|
| [The trireme Olympias on 23 February 2019](https://commons.wikimedia.org/wiki/File:The_trireme_Olympias_on_23_February_2019.jpg) | George E. Koronaios, CC BY-SA 4.0 | whole ship from the stern quarter: masts, steering oars, the round of the stern, aphlaston; measured with a camera fitted to it |
| [Olympias.1](https://commons.wikimedia.org/wiki/File:Olympias.1.JPG) | Templar52, attribution | bow: three-finned ram, eye, epotis with its anchor, brackets under the outrigger |
| [Olympias.2](https://commons.wikimedia.org/wiki/File:Olympias.2.JPG) | Templar52, attribution | from dead ahead: face of the ram, the two epotides |
| [Olympias.3](https://commons.wikimedia.org/wiki/File:Olympias.3.JPG) | Templar52, attribution | stern from below: sternpost, laths, blade of the steering oar |
| [Trireme cut-fr](https://commons.wikimedia.org/wiki/File:Trireme_cut-fr.svg) | Eric Gaba, CC BY-SA 3.0 | midship section with a scale: heights of the three rows, seats, thole pins |
| [Triere Olympias at Paleon Faliron Museum](https://commons.wikimedia.org/wiki/File:Triere_Olympias_at_Paleon_Faliron_Museum.JPG) | Filos96, public domain | oars, blades and leather sleeves from the bow |
| [Trireme Olympias](https://commons.wikimedia.org/wiki/File:Trireme_Olympias.jpg) | Michael J. Taylor, CC BY-SA 3.0 | timbers under the ram, colour of bare pine |
| [ACMA Relief Lenormant](https://commons.wikimedia.org/wiki/File:ACMA_Relief_Lenormant.jpg) | author not given, CC BY-SA 2.5 | relief of about 400 BC: top rowers between posts under a flat deck |

Texts: Morrison, Coates, Rankov, *The Athenian Trireme* (2000); Fourdrinoy and others 2019 (arXiv 1905.13024) on hull lines; [Athlit ram](https://en.wikipedia.org/wiki/Athlit_ram) for the sleeve and fins.

## How it is built

Hull from nine stations, planked with real strakes of 6.5 m over caulking, pitch below the water. 170 oars that hang between two bones a side, which is exactly how a stiff pole turns about its thole. 62 rowers of the upper row, each with both hands on his own handle, sliding on his seat as crews did on their cushions. Linen sails simulated as cloth, blown and hanging; the game blends the two. Nation's colours on sails, the panel along the outrigger, shields, crests and flag.

She fights with her ram, as Athens did: the other ship turns to get away, she gathers way and takes her in the after quarter, stops with the ram in the planks and backs off. How near she comes follows from the length of the one and the breadth of the other (`Ramming.kt`), so neither goes through the other, at any zoom.

## Liberties

- The deck is 3.8 m wide instead of 5.3, or nobody would see her rowers. Its posts stand under its edge, not on the outrigger.
- The two lower rows have oars but no people, as one could not see them.
- Oars are 0.80 m apart, as her outrigger had to end before the steering oars. Ropes are about twice as thick as real ones, which is one pixel.
- Ships took their masts down before they fought. In the game she keeps her sails, as a mast that vanishes would look like a fault.

## Missing

Lines plan, a view from above, a film of her under oars, a museum model. Hosts that would have them: see [README](README.md).
