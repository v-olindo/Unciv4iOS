# rails-metal: railways and structural/sheet metal, eras 4-7, whole world

Materials, measurements and credits: `rails-metal.json` (21 entries). "(s)" = read only in a search result's summary. "Estimate" = not in a source.

## The track, from top to bottom
| part | real size | material |
|---|---|---|
| gauge | 1.435 m between the heads | |
| rail head | 0.070-0.075 wide; bright band about 0.05 (estimate) | rail-head-polished, **metallic 1** |
| rail side | Europe 60E1 0.172 high, foot 0.150; UK BS113A 0.159 / 0.140, bullhead 95R 0.145 / 0.070; US 136RE 0.186 / 0.152 (s) | rail-side-rust, **metallic 0** |
| timber sleeper | UK 2.59 x 0.254 x 0.127, every 0.787, closing to 0.617 at joints (LMS 1928); US every 0.48-0.50 | new -creosoted, old -weathered |
| concrete sleeper | B70 2.60 x 0.30 x 0.234; G44 2.50 x 0.285 x 0.200; UK spacing 0.65 (s), US 0.61 | sleeper-concrete |
| ballast | stones 31.5-50 mm (s); shoulder 0.15-0.45, usually 0.30-0.40; at least 0.15 deep, no gain beyond 0.30 except high speed | ballast-* |
| double track | centres UK 3.40, German high speed 4.50-4.70 (s); US about 4.0-4.3 (estimate) | |

Sources: https://en.wikipedia.org/wiki/Railroad_tie , https://en.wikipedia.org/wiki/Track_ballast , https://www.cranerailclips.com/rail-dimensions/dimensions-of-railroad-tracks/ (s), https://www.cranerailclips.com/136-lb-rail/ (s), British Steel data sheet (s, URL in the JSON), https://www.mmrs.co.uk/technical-articles/modern-permanent-way-3/ (s), https://www.romicgroup.com/permanent-way/concrete-railway-sleepers/ (s), https://pdfcoffee.com/bs-en-13450-2013-pdf-free.html (s), https://rmweb.co.uk/topic/118289-track-spacing/ (s), https://en.wikipedia.org/wiki/Track_spacing (s).
Encyclopaedia Britannica 1911, half of an English double track: 3 ft from the centre line to the rail, 5 ft 2 in between rail centres, 4 ft 6 in from rail to ballast foot. That gives 3.40 m track centres, agreeing with the modern UK figure. https://commons.wikimedia.org/wiki/File:EB1911_Railways_-_Half_of_English_Double_Track.jpg (read from a small copy; the total is unclear there).

What the eye reads from above, in this order: two thin bright lines; a brown band between the rails; the sleeper rhythm; paler ballast at the shoulders. In the Soham photograph the ballast between the rails is half as bright as outside (.16 against .32); at Tating it is also browner. Clean stone between the rails is right only on new track.

## By era
- **4 (c.1750-1900)**: flat-bottom rail from the 1830s in America and on the Continent; in Britain rail in cast-iron chairs with wooden keys. Timber sleepers. Ballast of stone, gravel, slag, cinders, sand or burnt clay. https://en.wikipedia.org/wiki/Rail_profile
- **5**: the same, heavier; creosoted sleepers, broken stone on main lines.
- **6**: prestressed concrete sleepers spread after the Second World War; flat-bottom rail replaces bullhead in Britain; long welded rail, so no joint rhythm. https://en.wikipedia.org/wiki/Concrete_sleeper
- **7**: concrete and spring clips on main lines; timber still usual in the United States (estimate) and on branch lines.

Anachronisms: concrete sleepers as the normal case before about 1945 (trials from 1884); spring clips before the 1950s (estimate); Corten buildings before 1964; corrugated iron before 1829; trapezoidal coated cladding before era 6; riveted girders in era 7.

## Metallic 1 or 0
Only bare metal seen directly is metallic: the wheel-polished rail head, new galvanised sheet, new copper, aluminium, stainless steel. Paint, rust, verdigris, lead and zinc carbonate, and brake dust are dielectric, so 0. Independent check: the Poly Haven scan "Corrugated iron 02" has practically zero in its metal channel. Never use values between 0 and 1 for a whole surface; mix two materials with a mask instead.

## Iron and steel in buildings and bridges
- **Red oxide**: Forth Bridge, 1890 and again in the topcoat of 2002-2011 (https://www.theforthbridges.org/forth-bridge/history/restoration, s). The Eiffel Tower was Venetian red at first, ochre from 1892, yellow-brown in 1907 (https://www.toureiffel.paris/en/news/130-years/what-colors-has-tower-sported-over-years, s).
- **Dark green and stone colour** for Victorian railings and columns (https://www.buildingconservation.com/articles/historicrailings/historicrailings.htm, s); pale lead grey before (s). Black and grey are estimates here.
- **Corrugated iron**: patent 1829; wrought iron until about the 1890s, then steel; pitch 76 mm now, 25-125 historically; side lap 1.5 corrugations, end lap 150 mm (https://en.wikipedia.org/wiki/Corrugated_galvanised_iron); 24 in wide with eight 3 in corrugations 3/4 in deep (s, Spennemann). Painted with red lead paint until the 1920s (s). One roof normally mixes grey, streaked and brown sheets.
- **Weathering steel**: 1933 railway wagons, 1964 first building and highway bridge; stains what lies below (https://en.wikipedia.org/wiki/Weathering_steel).
- **Roof sheet**: copper, lead and zinc show ribs every 0.4-0.6 m (s).

Typical combinations: station = brick or stone walls + iron-paint-dark columns + corrugated or zinc canopy; goods shed = corrugated-painted or -galvanised on a timber frame; railway bridge = stone piers + iron-paint-red-oxide or steel-paint-grey; public building = ashlar + copper-verdigris dome or lead-zinc-sheet; factory era 7 = cladding-profiled-coated.

## Table (only cells of this group)
| era | walls | trim | roof | street/track | civic, temple roof | market | harbour | farm | bridge |
|---|---|---|---|---|---|---|---|---|---|
| 4 | corrugated-painted (sheds, tin churches) | iron-paint-dark | corrugated-galvanised, lead-zinc-sheet | rail-*, sleeper-timber-*, ballast-grey, -basalt-slag, -brake-dust | copper-verdigris, lead-zinc-sheet | iron-paint-dark | iron-paint-red-oxide | corrugated-rusted | iron-paint-red-oxide, iron-paint-dark |
| 5 | corrugated-galvanised, -painted | iron-paint-dark | corrugated-*, lead-zinc-sheet | as 4 + ballast-granite-pale | as 4 | iron-paint-dark | steel-paint-grey, corrugated-rusted | corrugated-rusted | steel-paint-grey, iron-paint-red-oxide |
| 6 | cladding-profiled-coated | metal-aluminium-stainless | corrugated-galvanised | sleeper-concrete, ballast-* | copper-verdigris | corrugated-galvanised | steel-paint-grey | corrugated-* | steel-paint-grey, steel-corten |
| 7 | cladding-profiled-coated, steel-corten | metal-aluminium-stainless | cladding-profiled-coated | as 6 | copper-verdigris, lead-zinc-sheet | metal-aluminium-stainless | steel-paint-grey | cladding-profiled-coated | steel-corten, steel-paint-grey |

## Needs for geometry
Ballast bed as a low trapezoid with sloped sides; two raised rails whose top face has its own material; sleepers as boxes 0.02-0.03 proud, or in the normal map from a distance. Corrugation (pitch 0.076) is finer than a pixel in the city view: keep it in the normal map and let roughness rise with distance. Ridge caps and standing seams are worth real geometry only on large roofs.

## Gaps
- No photograph measured for steel-paint-grey, cladding-profiled-coated, black paint, bronze, zinc, slag and cinders; their colours are estimates.
- US tie section, US track centres, steel sleeper size, German 0.60 spacing, rivet sizes: estimates.
- Limestone is not named in either photograph behind ballast-grey.
- Dimensions marked (s) come from suppliers' pages seen through search summaries, not from the standards.
- Hosts refused: none requested directly in this cell; only Wikipedia, Commons and WebSearch were used. Pages behind (s) links were not opened.
