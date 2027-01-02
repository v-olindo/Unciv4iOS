# Where world wonders stand

Since 2 January 2027 a world wonder stands on land like that of the real one, if its city has any near: the Statue of Liberty and the Colossus in the water before the harbour, Cristo Redentor on a hill, Machu Picchu *is* the mountain. Wonders that belong into a city stay there. This changes only the picture: no rule, no saved game and nothing of the 2D map.

[Machu Picchu](screenshots/wonders/sites-Machu-Picchu.jpg), [Liberty, Cristo Redentor, Colossus, Petra](screenshots/wonders/sites-1.jpg), [the other five](screenshots/wonders/sites-2.jpg): each on its site, and with a city that has nothing but flat grass, at the closest and the default zoom. [With units, roads, farms and half built, and in Economy](screenshots/wonders/sites-in-use.jpg).

## How a place is chosen

`android/assets/Models3D/WonderSites.json` lists for each wonder where the real one stands and the kinds of tiles that are like it, best first. `WonderSites.kt` looks at the tiles around the city (1 away, 2 for Machu Picchu, as its rule says) and takes the one with the best kind; then the nearer one, one without a resource, and rather before than behind the city, where its name plate would hide it. It never takes a city, a natural wonder, a tile of another city, or one with another wonder on it. If no tile fits, the wonder has its old place in the city.

- **Only the land counts**, not woods, farms or borders, which change in the course of the game. So a wonder does not move, except in one case: a tile that belonged to nobody when it was built is later taken by another city.
- **Only wonders modelled with ground of their own** (`tools/wonders3d`, ten so far) leave the city. The other 30 have their entry, and move once they are remade: on its own, one of the old models would look put down on the grass.
- **Wonders of mods** have no entry and stay in the city. The file is read from the game only, so a mod cannot add one yet.

## Its ground

Each model brings its rock, sand, island or ditch, and the edge fades into what lies there (`o["fade"]`), on the slope of that tile. Machu Picchu fills its tile like Mount Fuji: the mountain that stood there is taken away and a low foot left, with the texture of the land around. In the water the rock goes on below the surface. Land wonders are drawn up to 1.9 times as large as modelled, in the water 1.55 times, in the city 1.25 times. Trees, fields and houses keep off it, and roads go around it: it is a `Ground` like those of villages and forts (`TileDecorator.groundOf`), so everything that asks the `Clearing` of a tile knows it.

Without a fitting tile the wonder stands in the city on the town's own ground. Houses and plants leave it its whole width.

## How the tile stays readable and usable

| On the tile | What happens |
|---|---|
| Units | Stand in the middle of the tile as always; on land the wonder is set 0.34 towards the back, in the water 0.36 towards the city. They still cover a part of a low wonder (Stonehenge, the pyramids) while they stand there. On a mountain hardly any unit can stand. |
| Roads, railways | Curve around it. |
| Farms and other improvements | Are drawn beside it, in the room that is left. |
| Resources | Their tiles are avoided: one is taken only if the others are a whole kind worse. Then the resource stands beside it. |
| Yields, resource icons, borders, lenses, taps | Do not change, as they belong to the tile. A tap on the wonder chooses that tile and shows the name of the wonder. |
| Work in progress | The four stages stand on the same tile from the first quarter on. |
| Economy, devices without ASTC, the view from high above | The simple version stands in the same place. |

## The sites

"Cities" and "empires": how often a city, or at least one of four neighbouring cities, had such land, in 3,836 cities on 24 generated maps (Pangaea, two continents, Perlin, archipelago; medium; six seeds each). Cities were put at random on land with at least 8 useful tiles within 2, at least 4 apart. People settle by rivers and coasts on purpose, so for those the true share is higher.

| Wonder | The real place | Tiles, best first | Cities | Empires |
|---|---|---|---|---|
| Temple of Artemis | marshy plain by the river Cayster, before the city of Ephesus | flat + river, flat + shore, flat | 98% | 100% |
| **Stonehenge** | open chalk downland of Salisbury Plain | flat + grassland, flat + plains, flat, hill | 100% | 100% |
| The Great Library | palace quarter of Alexandria | in the city |  |  |
| **The Pyramids** | edge of the desert above the floodplain of the Nile | flat + desert + river, flat + desert, flat + plains + river, flat + plains, flat | 98% | 100% |
| Mausoleum of Halicarnassus | terrace above the harbour of Halicarnassus | hill + shore, shore, hill | 89% | 100% |
| **Statue of Zeus** | sacred grove at the foot of a hill, where the Kladeos meets the Alpheios | flat + river, flat + grassland, flat + plains, flat | 98% | 100% |
| The Great Lighthouse | islet of Pharos before the harbour | coast, shore | 54% | 88% |
| Hanging Gardens | bank of the Euphrates | flat + river, flat + desert, flat + plains, flat | 98% | 100% |
| **Terracotta Army** | plain at the foot of Mount Li, beside the tomb of the First Emperor | flat + beside-mountain, flat + plains, flat + grassland, flat, hill | 100% | 100% |
| The Oracle | terraces on the slope of Mount Parnassus | hill + beside-mountain, hill, flat + beside-mountain | 71% | 99% |
| **Petra** | gorge in the sandstone of the Jordanian desert | flat + desert + beside-mountain, flat + desert, hill + desert, hill + beside-desert, flat + beside-desert | 56% | 97% |
| **Great Wall** | ridges of the northern frontier; the model brings one of its own | flat + beside-mountain, flat + plains, flat, hill | 100% | 100% |
| **Colossus** | mouth of the harbour of Rhodes | coast, shore | 54% | 88% |
| Hagia Sophia | first hill of Constantinople, by the palace | in the city |  |  |
| Great Mosque of Djenne | market square of Djenné | in the city |  |  |
| Chichen Itza | clearing in the forest of Yucatán | flat + plains, flat + grassland, flat | 98% | 100% |
| **Machu Picchu** | saddle between two peaks above the Urubamba, 2,430 m | mountain (2 away) | 30% | 76% |
| Angkor Wat | cleared jungle, within a moat | flat + river, flat + grassland, flat + plains, flat | 98% | 100% |
| Alhambra | spur of the Sabika hill above Granada | hill + river, hill + beside-mountain, hill | 66% | 99% |
| Notre Dame | Île de la Cité, in the middle of Paris | in the city |  |  |
| Sistine Chapel | Vatican palace | in the city |  |  |
| Forbidden Palace | centre of Beijing, on its axis | in the city |  |  |
| Leaning Tower of Pisa | cathedral square of Pisa | in the city |  |  |
| Himeji Castle | Himeyama hill over the castle town | hill, flat + river, flat | 100% | 100% |
| Taj Mahal | south bank of the Yamuna, in a walled garden | flat + river, flat + grassland, flat + plains, flat | 98% | 100% |
| Porcelain Tower | south bank of the Qinhuai, outside of the gate of Nanjing | flat + river, flat + grassland, flat + plains, flat | 98% | 100% |
| Kremlin | Borovitsky hill, in the middle of Moscow | in the city |  |  |
| The Louvre | right bank of the Seine, in the middle of Paris | in the city |  |  |
| Big Ben | north bank of the Thames at Westminster | in the city |  |  |
| Brandenburg Gate | end of Unter den Linden in Berlin | in the city |  |  |
| Eiffel Tower | Champ de Mars by the Seine | in the city |  |  |
| **Statue of Liberty** | Liberty Island in Upper New York Bay | coast, shore, flat + river | 65% | 95% |
| Neuschwanstein | crag above the gorge of the Pöllat, before the Alps | hill + beside-mountain, hill, flat + beside-mountain | 71% | 99% |
| **Cristo Redentor** | summit of Corcovado, 700 m above Rio de Janeiro | hill + shore, hill + beside-mountain, hill, flat + shore | 89% | 100% |
| Pentagon | flat land by the Potomac, across from Washington | flat + river, flat + grassland, flat + plains, flat | 98% | 100% |
| Sydney Opera House | Bennelong Point, in the harbour | shore + flat, shore | 54% | 88% |
| Great Firewall | no place | in the city |  |  |
| CN Tower | former railway lands by the lake in Toronto | in the city |  |  |
| Hubble Space Telescope | orbit; launched from the coast of Florida | shore + flat, flat + desert, flat + plains, flat | 98% | 100% |
| United Nations | Turtle Bay, by the East River in Manhattan | in the city |  |  |

Bold: stands there now. `shore` is land by the sea, `coast` the water itself.

## Proposal: restrictions on building them

**Nothing of this is in the game.** It is for the owner to decide.

First, what was wrong with Machu Picchu: the rules have always asked for a mountain owned by the city within 2 tiles, as Civilization V does. It could not be built without one; the 3D map only drew it on flat ground in the town. That is mended by the sites above. Five more wonders have a rule like it. So restrictions are not needed to make the pictures right; they would be a change to how the game is played.

Already in the rules (Gods & Kings):

| Wonder | Requirement | In Civilization V | Cities | Empires |
|---|---|---|---|---|
| Machu Picchu | `Must have an owned [{non-[Natural Wonder]} {Mountain}] within [2] tiles` | the same | 30% | 76% |
| Neuschwanstein | `Must have an owned [{non-[Natural Wonder]} {Mountain}] within [2] tiles` | the same | 30% | 76% |
| Petra | `Must be next to [Desert]` | the same | 38% | 89% |
| The Great Lighthouse | `Must be next to [Coast]` | coastal city | 35% | 70% |
| Colossus | `Must be next to [Coast]` | coastal city | 35% | 70% |
| Sydney Opera House | `Must be next to [Coast]` | coastal city | 35% | 70% |

Could be added, the most sensible first. Civilization V has no requirement of land for any of these as far as I know; for the Statue of Liberty, Hanging Gardens and Alhambra I looked for one and found none that is reliable, for the others I did not find a source that says so either way.

| Wonder | Proposed | Why | Cities | Empires | My advice |
|---|---|---|---|---|---|
| Statue of Liberty | `Must be next to [Coast]` | stands on an island in a harbour | 35% | 70% | yes |
| Cristo Redentor | `Must be next to [Hill]` | stands on a summit | 67% | 99% | yes |
| The Oracle | `Must be next to [Hill]` | slope of Parnassus | 67% | 99% | yes |
| Alhambra | `Must be next to [Hill]` | spur above Granada | 67% | 99% | yes |
| Himeji Castle | `Must be next to [Hill]` | castle hill | 67% | 99% | yes |
| The Pyramids | `Must have an owned [Desert] within [3] tiles` | edge of the desert | 74% | 99% | no: an early wonder, and few first cities own 3 tiles around them |
| Hanging Gardens | `Must have an owned [River] within [2] tiles` | bank of the Euphrates | 32% | 63% | only if generated maps had more rivers |
| Angkor Wat | `Must have an owned [River] within [2] tiles` | moat and basins fed by rivers | 32% | 63% | no: more than a third of the empires would be left out |
| Taj Mahal | `Must have an owned [River] within [2] tiles` | bank of the Yamuna | 32% | 63% | no: more than a third of the empires would be left out |
| Porcelain Tower | `Must have an owned [River] within [2] tiles` | bank of the Qinhuai | 32% | 63% | no: more than a third of the empires would be left out |
| Mausoleum of Halicarnassus | `Must be next to [Coast]` | above a harbour | 35% | 70% | no: three early wonders by the sea are enough |
| Chichen Itza | `Must have an owned [Jungle] within [2] tiles` | cleared forest of Yucatán | 51% | 93% | no: workers cut the jungle down, and then it could no longer be built |

The other 22 have no place that says anything about the land (palaces, cathedrals, towers in cities) or stand on ordinary flat land, which nearly every city has (Stonehenge, Terracotta Army, Statue of Zeus, Temple of Artemis, Great Wall, Pentagon, Hubble).

What to weigh:
- All these uniques exist, and the AI already obeys them as it does for Machu Picchu. They go into `Buildings.json` of the two base rulesets. Their texts are made of parts that are already translated.
- They count what is there when the building is chosen. Saved games in which the wonder stands already are not touched; one in the works in a city that does not qualify is dropped from its queue.
- The more wonders want coast, the better the coastal capital. With Liberty there would be four.

Sources for Civilization V: the lists of wonders at [CivFanatics](https://civfanatics.com/civ5/info/world-wonders/brave-new-world/) (Petra), the [Civilization Wiki](https://civilization.fandom.com/wiki/List_of_wonders_in_Civ5) and [StrategyWiki](https://strategywiki.org/wiki/Sid_Meier%27s_Civilization_V/Wonders) (coast, mountain), read through search results, as the pages themselves cannot be opened from here.

## What is weak

- A unit covers much of a low wonder while it stands on its tile.
- A snowy mountain south of Machu Picchu hides a part of it. The rule does not look for that.
- In Economy the soldiers of the Terracotta Army are missing: its simple version has too few triangles for them.
- Liberty in a town without water stands on its star-shaped fort as if it had been brought there. The proposal above would end that.

## Checked

`WonderSitesTest`: every wonder of the ruleset has an entry in known words; each finds the land it needs; without it, it stays in the city; no two share a tile; a wonder does not move for what is built later, farms or woods.
