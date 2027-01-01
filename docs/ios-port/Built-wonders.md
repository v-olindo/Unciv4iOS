# Built world wonders

They stand inside the city that built them (up to four) and on the card when one is finished. This lists how each is made now, worst first, and is the order in which they are to be remodelled to the standard of Mount Fuji; the method is in [Natural-wonders.md](Natural-wonders.md#how-to-make-them).

Now: 40 models, each a function in `tools/buildings3d/wonders.py` made of boxes, turned profiles and columns, with the shared materials of `Buildings.png`, baked shade, and one simpler version for far away. Together 95,723 triangles near and 31,177 far. No photographs were used for any of them; dimensions of most were checked (`tools/buildings3d/README.md`).

Ranked from pictures of the previewer, not in the game, and by eye: what does not look like the monument comes before what is only plain. Pictures: [one](screenshots/wonders/built-before-1.jpg), [two](screenshots/wonders/built-before-2.jpg).

| | Wonder | Triangles now: near / far | State | What is wrong |
|---|---|---|---|---|
| 1 | Statue of Liberty | 1,034 / 891 | | a tube for a robe, no face, a mitten for the tablet; folds, face and the stepped pedestal are what it is |
| 2 | Cristo Redentor | 1,606 / 504 | | a peg with two planks; the hill is a green pudding |
| 3 | Colossus | 649 / 419 | | a mannequin in trousers on a cake; no anatomy, no harbour |
| 4 | Machu Picchu | 952 / 633 | | a square stepped lawn with three eggs behind it; the real one is a saddle between two peaks with terraces that follow the slope |
| 5 | Petra | 1,600 / 792 | | a cut-out cliff with stretched stripes; the facade lies on the rock and is not cut into it |
| 6 | Great Wall | 2,616 / 487 | | a staircase of boxes that hangs in the air, no ridge under it |
| 7 | Statue of Zeus | 2,058 / 702 | | a robot on a throne, seen through a hole in the roof |
| 8 | Terracotta Army | 5,387 / 1,101 | | pegs in five troughs, no heads to speak of, no battle order |
| 9 | Stonehenge | 900 / 827 | | even, sharp dominoes; the real stones are worn, unequal and partly fallen |
| 10 | The Pyramids | 1,570 / 205 | | coarse steps like a toy, no casing left at the top of Khafre's, a box for a sphinx |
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

Two kinds need two ways:

- **Bodies and land** (statues, Machu Picchu, Petra, Great Wall, Stonehenge, the rock of Neuschwanstein): solids as distance volumes with `tools/landmarks3d/sculpt.py`, carved, baked and simplified, as the natural wonders are. Boxes cannot make them.
- **Buildings of straight lines**: stay in `wonders.py`, with more relief, real proportions and a setting that does not end in a square slab.
