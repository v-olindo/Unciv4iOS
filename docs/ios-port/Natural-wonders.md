# Natural wonders

The owner, after playing on the phone: "Wonders don't look great and need a lot more in depth modeling and web searches to use as references for modeling."

Made by `tools/landmarks3d` (see its README), drawn by `Landmarks.kt` with `LandmarkShader.kt`. Pictures: `screenshots/wonders/` ([the usual view, enlarged four times](screenshots/wonders/usual-view-enlarged.jpg)), taken in the simulator on Linux in Balanced, 1748 x 804 (iPhone 16 Pro at 2 pixels a point). **None of it has been seen on a phone.**

## Which there are

Fourteen can occur: ten in *Vanilla*, those and four more in *Gods & Kings*. Mount Kilimanjaro, Lake Victoria and King Solomon's Mines stand in the rulesets between `/*` and `*/`, so they only come with mods; their old models are still there for those.

[All as they were, from the camera of the discovery card](screenshots/wonders/all-moments-before.jpg) and [from the usual view](screenshots/wonders/all-play-before.jpg). They were (and those not done yet still are) put together in the game from rings of points and simple solids, coloured by vertex, with one pattern of stone laid over all.

| | State | What is wrong with the old one |
|---|---|---|
| Uluru | **done** | flat-topped block with a smeared pattern |
| Grand Mesa | **done** | two steps with a painted ring and a bright lid |
| Mount Kailash | **done** | a smooth cone with wavy stripes, cut off by the upper edge of the picture |
| Rock of Gibraltar | **done** | a tent of grey cloth |
| Barringer Crater | **done** | a ring of the ground's own few points, with boulders like dice |
| El Dorado | **done** | a stepped pyramid of boxes, six boxes as houses |
| Fountain of Youth | **done** | rocks like split logs, the water is three flat strips |
| Cerro de Potosi | **done** | a smooth brown cone |
| Sri Pada | **done** | a smooth cone with the pilgrims' steps as white dice |
| Krakatoa | **done** | a smooth cone with orange stains |
| Mount Fuji | **done** | a cone, too steep, snow with a soft edge |
| Mount Sinai | 25,991 / 5,196 / 897 | 111 | 107 KB / 459 KB | 278 KB | 0 |
| El Dorado | 26,000 / 5,199 / 900 | 309 | 108 KB / 463 KB | 281 KB | 0 |
| Fountain of Youth | 25,976 / 5,185 / 898 | 177 | 106 KB / 457 KB | 286 KB | 0 |
| Old Faithful | 26,000 / 5,199 / 899 | 146 | 110 KB / 463 KB | 260 KB | 0 |
| Great Barrier Reef, each tile | 26,000 / 5,200 / 900 | 15 | 110 KB / 464 KB | 169 KB | 0 |
| Old Faithful | **done** | a flat lump; the steam is good |
| Great Barrier Reef | **done** | coloured blots in a small spot of the sea |

## How to make them

Mount Fuji was the one of which the owner said "That's the kind of quality I'm looking for across the board with our 3D models." What made the difference, in this order:

1. **Look first.** Ten photographs side by side, from the air and from the ground, before a line is written. Write down the two or three things without which it is not that place, and what it is made of. The old models were made from the name alone, and several had the wrong shape altogether.
2. **Silhouette.** One function for the height of each place, drawn at 640 x 640 places. It has to be recognised as a grey shape, from the side and from the usual camera. That camera looks down steeply, so heights have to be exaggerated: about twice for what lies flat, and a mountain has to stand up to the map's own, which are 2 units high.
3. **Second forms, by cause.** Gullies run down from ridges, rubble lies under cliffs at the angle at which it can lie, beds are parallel, joints make blocks. `erode`, `settle` and noise along the right direction do that. Nothing repeats evenly: an even pattern was every time what looked wrong (organ pipes, stacked plates, camouflage).
4. **Carve in depth, do not paint.** `carve` takes ledges, caves and columns out of a solid, by 0.005 to 0.03 units. They then catch the sun and have shade.
5. **Colour by cause as well.** By height, steepness, what lies above, and where water runs, never by noise alone. Three to five colours from the photographs, duller than one thinks: the game's light adds warmth and contrast. Snow and plants lie where it is flat, rock shows where it is steep.
6. **Light baked per vertex**: how much of the sky and of the sun each place sees. It does more than any texture.
7. **Spend triangles where shape or colour change**: simplify from 400,000 with weights for normals and colour. 26,000 close by, 5,200 at the usual distance, 900 from high above, whatever the thing is.
8. **A setting.** A third of the tile belongs to what is around it: sand, scrub, scree, trees in scale with the thing, in thickets and not evenly. The edge breaks up into tongues, for each pixel.
9. **Look again**, in the game and not only in the previewer, close by and from the usual distance, next to the photographs. Nearly all took three or four rounds. If it needs its label, it is not done.

What of this carries over to other models: 1, 3, 5, 6, 8 and 9 to all; `sculpt.py` (solids as distance volumes, `bake`, `simplify`) to everything that is not built of straight lines. For buildings the same bake and weights apply, with edges kept (`normal_weight`).

## What each is modelled after

Read for form, colour and setting only. No photograph is in this repository, and nothing was taken from any game. Reached from here: Wikipedia, Wikimedia Commons and web search. Refused by the network: usgs.gov, nps.gov, parksaustralia.gov.au, whc.unesco.org; what is quoted from those came through the search's summary of them.

### Uluru

- **Form:** an island mountain of 348 m with a perimeter of 9.4 km, 3.6 km long. Its width is given as 1.9 or 2.4 km. From above an uneven oval; flat dome on top, higher at one end, steep all around.
- **Rock:** arkose, a coarse sandstone with much feldspar, in beds that were tilted until they stand almost on end (85 to 90 degrees). It has hardly any joints, so there are **no scree slopes**: walls meet the plain at once.
- **What makes it recognisable:** parallel furrows along the beds, over the top and down the sides; broad round buttresses with deep, shaded coves between them; hollows like a honeycomb and caves at the foot. The rust red is iron oxide.
- **From the air:** red sand speckled with spinifex and scrub, thicker in a ring around the foot where the water runs off; desert oaks.
- **In the model:** nine coves, none like the next, that differ on both sides; furrows, ribs, honeycomb patches, caves; dark streaks in the coves where water comes down. **Twice as high as it is** for its length, or it would be a pancake on the map.
- Sources: [Wikipedia](https://en.wikipedia.org/wiki/Uluru), [Parks Australia, geology](https://parksaustralia.gov.au/uluru/discover/nature/geology), [IUGS geoheritage](https://iugs-geoheritage.org/?p=3388), [WorldAtlas](https://www.worldatlas.com/mountains/uluru-ayers-rock.html), aerial and close photographs in [Commons, aerial](https://commons.wikimedia.org/wiki/Category:Aerial_photographs_of_Uluru) and [Commons](https://commons.wikimedia.org/wiki/Category:Uluru).

### Grand Mesa

- **Form:** 1,300 km², about 60 km long, 1,800 m above the valleys, top at some 3,300 m. Deeply notched outline.
- **Rock, from above:** basalt, more than 90 m thick in places, from at least 27 flows some 10 million years ago; under it shale and sandstone (Green River and Wasatch formations); about halfway down a cliff of sandstone (Mesaverde Group); at the foot yellow and grey Mancos shale.
- **What makes it recognisable:** the level top with its dark cliff, talus of grey boulders below it (30 to 40 degrees), slumped benches; **over 300 lakes** on top.
- **Plants:** spruce, groves of aspen that turn yellow, meadows; brush on the slopes. This comes from the photographs; no text was found for the zones.
- **In the model:** bays and headlands, all five layers in this order, basalt in columns, fourteen lakes, the wall of Crag Crest on top, some 430 spruces and firs and 60 aspens above, 190 trees on the slopes. **Higher and much smaller** than its shape would ask for, and the lakes far too large, so that both can be seen.
- Sources: [Wikipedia](https://en.wikipedia.org/wiki/Grand_Mesa), [USGS Professional Paper 617](https://pubs.usgs.gov/pp/0617/report.pdf), [USGS Open-File Report 67-282](https://pubs.usgs.gov/of/1967/0282/report.pdf) (talus), [GSA 2007](https://gsa.confex.com/gsa/2007AM/webprogram/Paper131567.html) (age), [Commons](https://commons.wikimedia.org/wiki/Category:Grand_Mesa).

### Mount Kailash

- **Form:** 6,638 m; a pyramid with four faces and a rounded top, apart from lower mountains around it. **Rock:** conglomerate with some sandstone, in level beds.
- **What makes it recognisable:** snow on every ledge with dark steps between, so that it looks striped; a deep vertical cleft in its southern face; brown, bare shoulders (all seen in photographs, no text confirms the beds or the cleft).
- **In the model:** a pyramid with edges, beds of uneven thickness that come and go, snow by how steep a place is, the cleft, four lower mountains with old snow. Higher for its width than it is, as mountains of the map next to it are 2 units high.
- Sources: [Wikipedia](https://en.wikipedia.org/wiki/Mount_Kailash), [The Wire Science](https://science.thewire.in/?p=336918), [GSA Today](https://rock.geosociety.org/net/gsatoday/archive/34/12/pdf/i1052-5173-34-12-12.pdf), [Commons](https://commons.wikimedia.org/wiki/Category:Mount_Kailash).

### Rock of Gibraltar

- **Form:** 426 m, a long, sharp ridge with several summits. The north and east are walls with scree, and with slopes of sand blown there in the ice ages; the west is a slope with scrub, steeper above; towards the south it gets lower. **Rock:** grey-white limestone of the Jurassic, some 600 m thick.
- **What makes it recognisable:** its side view, with the sheer northern end.
- **In the model:** all of that, **turned by a quarter**: the northern end is in the west, where the sun of this map stands, and the western slope looks at the player. Without the town, as it is found before there is one.
- Sources: [Wikipedia](https://en.wikipedia.org/wiki/Rock_of_Gibraltar), [Gibraltar Limestone](https://en.wikipedia.org/wiki/Gibraltar_Limestone), [Government of Gibraltar](https://www.gibraltar.gov.gi/geography), [Commons](https://commons.wikimedia.org/wiki/Category:Rock_of_Gibraltar).

### Barringer Crater

- **Form:** 1.2 km wide, 170 to 180 m deep, the rim 45 to 50 m above the plain. From above a square with round corners (seen in the photographs of the USGS). **Rock:** Kaibab limestone and Coconino sandstone, thrown out around it; a thin red layer on top (seen).
- **What makes it recognisable:** that outline; a band of cliffs right below the edge, rubble with gullies like the spokes of a wheel below it, a level floor with a pale spot; white blocks on the rim.
- **In the model:** all of that. The land sinks below the plain in its middle (`Relief.Crater`), as deep as the sea allows; the rim is three times as high as it is, or there would be nothing to see from the side.
- Sources: [Wikipedia](https://en.wikipedia.org/wiki/Meteor_Crater), [NASA Earth Observatory](https://earthobservatory.nasa.gov/images/2267/meteor-crater-arizona), [JPL](https://www.jpl.nasa.gov/images/pia03490-meteor-crater-az/), [Commons](https://commons.wikimedia.org/wiki/Category:Barringer_Crater).

### Mount Fuji

- **Form:** 3,776 m; a cone with a long hollow sweep, ever steeper towards a blunt top with a crater 500 m wide and its rim of eight peaks; on its southeastern side the hole of the eruption of 1707 (Hoei).
- **What makes it recognisable:** that line, and snow that reaches down in tongues between ribs of dark red cinders (seen).
- **In the model:** steeper than it is, as all mountains of this map; the Hoei crater towards the player; fir woods below, cherries at the foot.
- Sources: [Wikipedia](https://en.wikipedia.org/wiki/Mount_Fuji), [Commons](https://commons.wikimedia.org/wiki/Mount_Fuji).

### Krakatoa

- **Form:** after Anak Krakatau as it was before its flank fell into the sea in 2018: 333 to 338 m high, an even cone of dark cinders on an island of lava flows, green on one side.
- **What makes it recognisable:** black cone, smoke, glow (seen).
- **In the model:** four tongues of old lava down to the sea, one still glowing and slowly pulsing, sulphur around the mouth, a black shore, palms and jungle in the lee. Smoke comes from `Atmosphere` as before.
- Sources: [Anak Krakatoa](https://en.wikipedia.org/wiki/Anak_Krakatoa), [Nature Communications 2021](https://eprints.whiterose.ac.uk/174118/1/s41467-021-22610-5.pdf), [Commons](https://commons.wikimedia.org/wiki/Category:Anak_Krakatoa).

### Sri Pada

- **Form:** a steep, rounded cone with walls of bare rock on the shoulder of a wooded mountain (seen); 2,243 m.
- **In the model:** banded walls with green on the ledges, jungle around the foot with mist in it, the pilgrims' steps winding up, the shrine on its walled terrace.
- Sources: [Wikipedia](https://en.wikipedia.org/wiki/Adam%27s_Peak), [Commons](https://commons.wikimedia.org/wiki/Category:Adam%27s_Peak).

### Cerro de Potosi

- **Form:** 4,782 m, a wide, even cone, mostly bare; the altered core of a volcano. Its red comes from silica with iron. More than 600 mines at its height around 1600.
- **What makes it recognisable:** colour and evenness, scars and pale heaps of spoil (seen).
- **In the model:** rust, ochre and rose in bands, seventeen mouths of mines with fans of spoil below them, traces of roads, a smaller hill at its side.
- Sources: [Wikipedia](https://en.wikipedia.org/wiki/Cerro_Rico), [NASA Earth Observatory](https://earthobservatory.nasa.gov/images/151059/potosi-and-cerro-rico), [USGS](https://pubs.usgs.gov/publication/70018674), [Commons](https://commons.wikimedia.org/wiki/Category:Cerro_Rico).

### Mount Sinai

- **Form:** a blocky summit of red-brown granite above slopes of rubble, cut by joints into towers and slabs (seen). 2,285 m; alkaline granite. The steeper way up has 3,750 steps and starts behind Saint Catherine's Monastery of the 6th century.
- **In the model:** two sizes of blocks in rows, rounded by skins that have come off, rubble between them, the monks' steps, the monastery at its foot.
- Sources: [Wikipedia](https://en.wikipedia.org/wiki/Mount_Sinai), [Commons](https://commons.wikimedia.org/wiki/Category:Mount_Sinai).

### El Dorado

- **After** Lake Guatavita in Colombia: a round lake (19.8 ha) in a bowl of wooded hills. By the legend each new ruler of the Muisca, covered in gold dust, went out on a raft and gave gold to the water. Whether the story of El Dorado comes from this lake is disputed. A raft of gold that shows the ceremony is in the museum in Bogota (it was not found there).
- **What makes it recognisable:** the round green lake, and gold.
- **In the model:** the bowl, a beach, the cut in the rim by which treasure seekers tried to drain it (from general knowledge; not confirmed by a source read here), the golden raft with its ruler, four huts and four idols at the shore.
- Sources: [Lake Guatavita](https://en.wikipedia.org/wiki/Lake_Guatavita), [Muisca raft](https://en.wikipedia.org/wiki/Muisca_raft), [Commons](https://commons.wikimedia.org/wiki/Category:Muisca_raft).

### Fountain of Youth

- Nobody knows one, so it is composed freely: a spring that falls from a horseshoe of mossy rock into basins of sinter, one below the other, like those that hot springs build. Cherries, flowers, spray.

### Old Faithful

- **Form:** a low mound of grey-white sinter in terraces with a hole in its middle, in an open place among pines. It throws water 32 to 56 m high for 1.5 to 5 minutes, every 90 minutes or so.
- **What makes it recognisable:** the column of water and steam; rills stained yellow, orange and brown by bacteria; blue springs with coloured rings around it (from general knowledge of the basin; no photograph could be fetched).
- **In the model:** all of that. It erupts for most of every 16 seconds and steams in between ([moving](screenshots/wonders/old-faithful.gif)).
- Sources: [Wikipedia](https://en.wikipedia.org/wiki/Old_Faithful), [National Park Service](https://www.nps.gov/places/old-faithful-geyser.htm) (through the search only).

### Great Barrier Reef

- **What makes it recognisable from the air:** a long brown edge with a line of surf towards the dark open sea, turquoise lagoon with patches of coral behind it, deep blue passages, a small cay of sand (seen).
- **In the model:** all of that, lying flat on the sea and fading into it. Two tiles side by side, as the game places them, make one barrier.
- Sources: [Wikipedia](https://en.wikipedia.org/wiki/Great_Barrier_Reef), [Commons, aerial](https://commons.wikimedia.org/wiki/Category:Aerial_photographs_of_the_Great_Barrier_Reef).

## What they cost

| | Triangles: close / usual / from high above | Plants | On the GPU: always / also while close | File | Textures |
|---|---|---|---|---|---|
| Uluru | 25,999 / 5,200 / 899 | 204 | 110 KB / 463 KB | 269 KB | 0 |
| Grand Mesa | 25,997 / 5,179 / 899 | 689 | 107 KB / 460 KB | 284 KB | 0 |
| Mount Kailash | 25,999 / 5,200 / 899 | 55 | 108 KB / 460 KB | 291 KB | 0 |
| Rock of Gibraltar | 25,999 / 5,196 / 897 | 378 | 108 KB / 462 KB | 281 KB | 0 |
| Barringer Crater | 26,000 / 5,197 / 898 | 210 | 109 KB / 463 KB | 277 KB | 0 |
| Mount Fuji | 25,999 / 5,200 / 899 | 393 | 108 KB / 462 KB | 272 KB | 0 |
| Krakatoa | 25,999 / 5,200 / 899 | 73 | 108 KB / 463 KB | 267 KB | 0 |
| Sri Pada | 26,000 / 5,198 / 900 | 591 | 108 KB / 461 KB | 283 KB | 0 |
| Cerro de Potosi | 25,999 / 5,200 / 899 | 101 | 108 KB / 461 KB | 273 KB | 0 |
| Mount Sinai | 26,000 / 5,196 / 896 | 111 | 106 KB / 459 KB | 279 KB | 0 |

- Measured with both in view, everything drawn, old models against new (Balanced, landscape): usual view 159,113 to 169,340 triangles and 40 to 42 draw calls; at zoom 2.2 216,525 to 226,752 and 36 to 38. All meshes on the GPU: 14,175 to 14,478 KB, plants included; each close level adds what the table says while it is there.
- **The benchmark's two games have neither of these two**, so its budgets say nothing about them yet. They have Krakatoa, Old Faithful, Mount Kailash, Barringer Crater, Fountain of Youth and Sri Pada, so those count.
- One draw call for each wonder in view; those not in view cost nothing. Plants are the usual pictures of trees, 5 to 11 triangles each, in the mesh of their neighbourhood.
- The close level is read on a thread of its own when the camera comes near, and freed 600 frames after it was last needed.
- "Always" is the most: each of the two simpler levels is made when it is first seen.
- Each pixel of a wonder reads three patterns of the ground's texture (four more readings of the shadow map in Full). It comes on top of the ground below it, which has been drawn before: as with buildings and plants, `discard` and blending keep a phone from skipping what is hidden. In the usual view a wonder covers well under 1% of the screen, on the discovery card about a fifth. **Not measured on a phone.** If it matters there, the part that is not an edge could be drawn without blending. No new pass.

## The discovery card

- The camera takes a wonder's size from its model and shows as much as fits into what the card leaves free, in landscape between the notch and the card, upright above the card. The middle of that room no longer counts the notch.
- Each model names the side it looks best from (`look`), where the camera comes to rest. All are seen from the southwest, as the sun stands in the west and faces that look south have only the light of the sky. If a mountain is in the way there, the camera still goes elsewhere.
- The medal on the card is a picture of the wonder ([all](screenshots/wonders/medals.jpg)), made by `tools/landmarks3d/medals.py` from the sim: 20 to 28 KB each in the app, 350 KB of texture while the card is open and none after.

## Strong and weak

- **Uluru.** Strong: outline, coves and furrows; its edge on the sand. Weak: the red of its plain ends with its tile, as the neighbours are ordinary desert or plains, and the honeycomb patches are hardly seen.
- **Grand Mesa.** Strong: the layers, the wooded top with its lakes. Weak: at the usual distance the lakes are only specks of blue; the shale at its foot is a little soft; one sees a hill-sized table, not a mountain 60 km long.
- **Mount Kailash.** Strong: after a third attempt dark rock with snow by height and slope, a few faint bands, the cleft. Weak: the brown apron ends with its tile like a rug.
- **Rock of Gibraltar.** Strong: the outline, the lit wall, the sharp crest, scrub in thickets, a village at its foot. Weak: the ledges of the wall are a little regular; there is no harbour; the sand slopes in the back are hardly ever seen.
- **Barringer Crater.** Strong: at every distance. Weak: seen from low down the rim looks more like a bowl set on the land than a hole in it.
- **Mount Fuji.** Strong: at every distance; a belt of thin wood now lies between forest and cinders.
- **Krakatoa.** Strong: the glow, cone and lava ([moving](screenshots/wonders/krakatoa.gif)). Weak: its shore is cut off a little hard where there is no surf.
- **Sri Pada.** Strong: the cone with its shrine in the mist. Weak: the steps are hard to follow.
- **Cerro de Potosi.** Strong: colour, spoil, mines. Weak: from the usual view it is a brown mound; there is little else to know it by, as in life.
- **Mount Sinai.** Strong: granite that looks like granite, a blocky summit. Weak: the monastery is simple.
- **El Dorado.** Strong: lake and raft from every distance. Weak: huts and idols hide behind the rim.
- **Fountain of Youth.** Strong: falls, basins, moss. Weak: the water in the basins stands quite still.
- **Old Faithful.** Strong: the eruption, the stains. Weak: from the usual view the column is thin.
- **Great Barrier Reef.** Strong: colours and outline. Weak: two tiles are the same twice; its water does not move.
- **Around them:** ordinary hills next to them have a few large, smooth facets of grey rock, and now look coarser than the wonder. That is the graphics session's.
