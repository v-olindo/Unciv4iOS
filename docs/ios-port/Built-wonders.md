# Built world wonders

They stand inside the city that built them (up to four), or, once remodelled, on a tile near it that is like the place of the real one ([Wonder-sites.md](Wonder-sites.md)), and on the card when one is finished. This lists them worst first, which is the order in which they are remodelled to the standard of Mount Fuji.

At the start: 40 models, each a function in `tools/buildings3d/wonders.py` made of boxes, turned profiles and columns, with the shared materials of `Buildings.png`, baked shade, and one simpler version for far away. Together 95,723 triangles near and 31,177 far. No photographs were used for any of them; dimensions of most were checked (`tools/buildings3d/README.md`).

Ranked from pictures of the previewer, not in the game, and by eye: what does not look like the monument comes before what is only plain. Pictures: [one](screenshots/wonders/built-before-1.jpg), [two](screenshots/wonders/built-before-2.jpg).

| | Wonder | Triangles of the old one: near / far | State | What is wrong |
|---|---|---|---|---|
| 1 | Statue of Liberty | 1,034 / 891 | **done** | a tube for a robe, no face, a mitten for the tablet; folds, face and the stepped pedestal are what it is |
| 2 | Cristo Redentor | 1,606 / 504 | **done** | a peg with two planks; the hill is a green pudding |
| 3 | Colossus | 649 / 419 | **done** | a mannequin in trousers on a cake; no anatomy, no harbour |
| 4 | Machu Picchu | 952 / 633 | **done** | a square stepped lawn with three eggs behind it; the real one is a saddle between two peaks with terraces that follow the slope |
| 5 | Petra | 1,600 / 792 | **done** | a cut-out cliff with stretched stripes; the facade lies on the rock and is not cut into it |
| 6 | Great Wall | 2,616 / 487 | **done** | a staircase of boxes that hangs in the air, no ridge under it |
| 7 | Statue of Zeus | 2,058 / 702 | **done** | a robot on a throne, seen through a hole in the roof |
| 8 | Terracotta Army | 5,387 / 1,101 | **done** | pegs in five troughs, no heads to speak of, no battle order |
| 9 | Stonehenge | 900 / 827 | **done** | even, sharp dominoes; the real stones are worn, unequal and partly fallen |
| 10 | The Pyramids | 1,570 / 205 | **done** | coarse steps like a toy, no casing left at the top of Khafre's, a box for a sphinx |
| 11 | Hubble Space Telescope | 3,091 / 1,359 | | a shuttle with the telescope beside it as a toy; the wonder itself is the smallest thing there |
| 12 | Great Firewall | 3,192 / 679 | | no real building to follow; busy neon boxes |
| 13 | Neuschwanstein | 1,718 / 534 | | one slab with pencils; the rock is white plaster |
| 14 | Himeji Castle | 1,886 / 686 | | stacked roofs, no white walls to be seen, so it reads as grey and not as the White Heron |
| 15 | Angkor Wat | 3,468 / 1,577 | | towers like beehives; they should be lotus buds with rows of tiers, and be higher |
| 16 | Porcelain Tower | 1,772 / 424 | | a green fir; hardly any white porcelain between the roofs |
| 17 | Hanging Gardens | 2,616 / 914 | | footballs in rows on a stepped box |
| 18 | Chichen Itza | 1,054 / 349 | | nine terraces blur to one slope; stairs without their serpents |
| 19 | Great Mosque of Djenne | 2,289 / 1,008 | | right idea, but the towers melt together and the roof is bare |
| 20 | The Great Lighthouse | 1,451 / 574 | | plain tiers, no island, no sea |
| 21 | Notre Dame | 2,043 / 461 | | good plan; west front too plain, pale tower tops |
| 22 | Alhambra | 2,260 / 560 | | toy battlements, mound like a cake |
| 23 | Kremlin | 4,016 / 2,012 | | a collection of toys: everything of equal size |
| 24 | Taj Mahal | 3,791 / 1,761 | | dome and plan good; facades without their deep arches |
| 25 | Sydney Opera House | 4,394 / 680 | | shells are right, their ribs flicker, the podium is brick |
| 26 | Hagia Sophia | 2,035 / 904 | | domes good; walls plain |
| 27 | The Oracle | 2,503 / 801 | | composition good; temple without detail |
| 28 | The Great Library | 1,798 / 840 | | unknown building; generic |
| 29 | Sistine Chapel | 1,573 / 273 | | outside plain in reality too |
| 30 | Temple of Artemis | 3,492 / 472 | | good; roof a single sheet |
| 31 | Mausoleum of Halicarnassus | 3,109 / 623 | | good; statues are chess pawns |
| 32 | Forbidden Palace | 5,067 / 915 | | good; roofs without lifted corners |
| 33 | The Louvre | 1,338 / 820 | | good |
| 34 | Pentagon | 1,268 / 636 | | good, little to add |
| 35 | United Nations | 908 / 483 | | good |
| 36 | Brandenburg Gate | 2,567 / 1,054 | | good; horses are tubes |
| 37 | Leaning Tower of Pisa | 4,035 / 858 | | good |
| 38 | CN Tower | 1,271 / 623 | | good |
| 39 | Big Ben | 1,656 / 917 | | good |
| 40 | Eiffel Tower | 5,690 / 819 | | the best of them |

## How they are made now

In Blender, by a script for each in `tools/wonders3d`: [how, and the rules](../../tools/wonders3d/README.md). In short:

- **The real thing first.** Where somebody has scanned or surveyed the monument under an open licence, that is the core of the model. It is cut, cleaned, given materials and light of its own, and what it lacks is modelled: pedestal, rock, terraces, paths, the ground around it.
- **Fine and simple.** The fine model (190,000 to 2.4 million triangles) is baked with Cycles onto a simple one of up to 22,000: colour, roughness, metal, normals, how much sky and how much sun each place sees.
- **It belongs where it stands.** No slab under it, no podium on a hill. Its own ground bends to the land and runs out into grass and paving in tongues, as the natural wonders do.
- **It is seen being built**, a quarter of the work at a time, as it was or may have been built.

## The ten done so far

What each looks like in reality, with measures and where they are from: [references](Built-wonders-references.md).

| | The real thing in it | Modelled around it | How it is seen being built |
|---|---|---|---|
| **Statue of Liberty** | the statue: a model by gravityjack (CC BY), true down to the seams of the copper plates and the windows of the crown | Hunt's pedestal and the star of Fort Wood after the drawings of the Historic American Engineering Record (fort half as wide as it is), meadow, bushes, path | fort and foot of the pedestal with a derrick; pedestal in a scaffold; Eiffel's iron pylon with the first copper at its foot; copper up to the shoulders |
| **Cristo Redentor** | the statue: photogrammetry by archeomatique (CC BY-NC) | pedestal of black granite, terrace with its prow, stairs, the summit of Corcovado with its woods | a terrace and a slab; a frame of concrete; the frame with its arms, the robe begun; robe up to the chest |
| **Colossus** | nothing is left of it. MakeHuman's body (CC0) in a Hellenistic stance with an antique head of Helios (by kolen after photographs, CC BY), cloak by cloth simulation, rays after Rhodian coins | round base of white marble with garlands, quay | as Philo of Byzantium tells it: cast upwards limb by limb inside a bank of earth that grows with it, with a ramp winding up |
| **Machu Picchu** | terraces, walls and 122 houses: survey model of Peru's Ministry of Culture (CC BY), a third steeper than true | ridge, jungle, Huayna Picchu; thatch on the 41 houses whose gables carry a ridge | the lower terraces; all terraces; the western houses; all houses. The roofs come last |
| **Petra** | front and cliff face: photogrammetry by shacharweis (CC BY) | the rock behind, court of sand, steps, rubble, the dark inside | carved from the top down, as the Nabataeans did: a ledge with masons sinks down the face |
| **Great Wall** | the watchtowers: drone survey of one in Hebei by Scandinavian, DroneScan China (CC BY), three times | the wall with its steps and battlements, battlements and a guardhouse on the towers, the ridge, woods and rocks | the earth core of the western half and the first tower; that half in brick, the next tower; the earth of the eastern half; its wall, and the last tower in a scaffold |
| **Statue of Zeus** | body and throne: asphaltango's model (CC BY), which goes back to Greenough's George Washington of 1840, who sits like Phidias's Zeus; the Victory of Samothrace by cosmowenman (CC BY) | sceptre and eagle, base with its gilded figures, black floor for the oil, a court of Doric columns in place of the temple that hid him, olive trees | floor, first columns and the timber core; all columns, he up to his knees; the entablature, he up to his chest; the roof, he without sceptre and Victory |
| **Terracotta Army** | warriors by pixol3d, kneeling archers by 3D-hannover, horses by tauricity (all CC BY) | pit, walls of rammed earth, paving, chariots, the Emperor's mound behind | the empty pit with heaps of soil; paving, walls and the first column; a team of horses and its chariot; most of the men |
| **Stonehenge** | every stone: photogrammetry by hermes3 (CC BY). 14 uprights stand in their own places; the gaps are filled with copies of them | the turf with ditch and bank, worn paths | pits in the chalk and the first trilithon; the trilithons and half the uprights; the first lintels from cribs of timber; most of them |
| **The Pyramids** | the Sphinx: artfletch's scan of the cast in Crystal Palace Park (CC BY). Scans of the pyramids themselves are made from films and too coarse | the pyramids block by block, the casing left on Khafre's, granite on Menkaure's, tombs, temple, desert, palms | Khufu's to a third, with its ramp; to three quarters, Khafre's begun; Khafre's to two thirds; Menkaure's, the Sphinx |

### What they cost

| | Fine, in Blender | Close (card, closest zoom) | Usual view | Simple, among the buildings | More while it is built: close / usual | Textures on the GPU, bytes: close / usual | File, bytes |
|---|---|---|---|---|---|---|---|
| Statue of Liberty | 484,955 | 15,780 | 4,055 | 1,573 | 4,114 / 1,484 | 1,252,576 / 313,000 | 367,999 + 1,252,583 |
| Cristo Redentor | 616,809 | 14,621 | 4,113 | 1,754 | 3,343 / 1,415 | 1,252,576 / 313,000 | 336,801 + 1,252,583 |
| Colossus | 187,194 | 19,397 | 3,853 | 1,819 | 4,156 / 1,597 | 1,252,576 / 313,000 | 463,754 + 1,252,583 |
| Machu Picchu | 458,859 | 11,487 | 6,227 | 2,501 | 1,618 / 618 | 1,252,576 / 313,000 | 323,043 + 1,252,583 |
| Petra | 602,904 | 14,661 | 4,609 | 2,491 | 1,860 / 460 | 1,252,576 / 313,000 | 317,163 + 1,252,583 |
| Great Wall | 812,958 | 11,068 | 4,833 | 2,493 | 3,609 / 1,133 | 1,252,576 / 313,000 | 364,990 + 1,252,583 |
| Statue of Zeus | 623,485 | 16,925 | 4,128 | 2,068 | 2,596 / 1,061 | 1,252,576 / 313,000 | 357,631 + 1,252,583 |
| Terracotta Army | 2,407,412 | 18,448 | 6,304 | 2,118 | 1,021 / 546 | 1,252,576 / 313,000 | 422,065 + 1,252,583 |
| Stonehenge | 625,685 | 16,054 | 3,299 | 1,862 | 3,505 / 2,023 | 1,252,576 / 313,000 | 361,250 + 1,252,583 |
| The Pyramids | 1,031,081 | 9,545 | 3,689 | 1,853 | 3,472 / 2,446 | 1,252,576 / 313,000 | 297,396 + 1,252,583 |

Each is one draw call, and one more in the shadow pass. What is off the screen is not loaded, and what has not been looked at for 600 frames is given up. Two cities that build the same wonder share its pictures. The pictures of half the size are for views nearer than the usual one. In that and farther out all wonders share two sheets of small copies (`MonumentSheet`, 128 x 128 each, 0.74 MB for both), so that any number of them takes two texture bindings. Before that, each took two of its own, and the late game went over the limit of the benchmark (49 and 53 bindings in Balanced and Full, limit 47 and 51; now 38 and 42).

### Strong and weak

Pictures: each in the game [before and after](screenshots/wonders/StatueofLiberty-game.jpg) (`<name>-game.jpg`) and [as a model](screenshots/wonders/StatueofLiberty-model.jpg) with wires, maps and stages (`<name>-model.jpg`); [all stages in cities](screenshots/wonders/built-1-stages.jpg); [beside Mount Fuji](screenshots/wonders/built-1-beside-fuji.jpg); [the usual zoom](screenshots/wonders/built-1-default-zoom.jpg). The same for the second five: [stages](screenshots/wonders/built-2-stages.jpg), [beside Fuji](screenshots/wonders/built-2-beside-fuji.jpg), [usual zoom](screenshots/wonders/built-2-default-zoom.jpg).

| | Strong | Weak |
|---|---|---|
| Statue of Liberty | pose, folds and face are the real ones; pedestal and fort after the measured drawings | the fort is half as wide as it is; the flame is small for its gold to be seen |
| Cristo Redentor | the statue itself; the summit with its woods | the back of the scan was rough and is smoothed; the scan's author made it from images found online |
| Colossus | bronze that shines and has gone brown in its folds; antique head; building it inside a bank of earth | invented where nothing is known, which is nearly everywhere; not astride a harbour, which some will expect |
| Machu Picchu | every terrace and house where it is | so much of it that houses are a few pixels each; the jungle in front hides the lower terraces from the usual view |
| Petra | the facade to its capitals; grows from the top down | the scan was made from images found online; sides and back are invented rock |
| Great Wall | towers of real brick; it climbs, and one sees both sides of it | a stretch of 110 m that ends at a tower on either side; inside a city with walls of its own it stands beside them |
| Statue of Zeus | gold, ivory and the whole pose; the court gives him scale | he sat indoors; where a city lies on a steep hill the turf before the court hangs down like a curtain |
| Terracotta Army | 92 men and 8 horses, and one sees every one; the order of battle | the real pit has eleven columns; from the usual view it is a brown pattern; the men are of two kinds only |
| Stonehenge | the real stones | whole, as it was meant to be: whoever looks for the ruin will miss it; some stones are seen twice |
| The Pyramids | the courses, the cap of Khafre's, the Sphinx's face | closer together than they are; in green country their sand is a light patch |

For all of them: city banners and trees of the town may stand in front; nothing has been seen on a phone yet, only in the simulator.
