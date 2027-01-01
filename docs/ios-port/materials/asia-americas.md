# Materials of East Asia, South Asia, Mesoamerica, the Andes and Oceania

Research for the PBR materials of the group `asia-americas`. Materials: `tools/materials3d/library/asia-americas/`; who uses which: `tools/materials3d/assign/asia-americas.json`; patterns: `tools/materials3d/patterns/asia_americas_*.py`.

## Sites that the network refused

Nothing that was indispensable. These would settle sizes and dates that are estimates now:

| Host | For |
|---|---|
| `projects.mcah.columbia.edu` (JAANUS) | Japanese building terms with measures: tiles, bark and thatch roofs, paints |
| `www.getty.edu`, `www.latinamericanstudies.org` | adobe and quincha: brick sizes, build-up, earthquake-proofing |
| `www.arct.cam.ac.uk` | stone cutting at Uxmal: sizes of Puuc blocks |
| `whc.unesco.org`, `www.mdpi.com`, `core.ac.uk`, `www.nature.com` | nomination files and papers on stones and mortars |
| `dl-iesl.nsf.gov.lk`, `cseindia.org` | bricks of Sri Lanka; earth and bamboo building in India |

Wikimedia Commons answers, but limits requests by address. `research/commons.py` puts all requests into one queue.

## How to read this

- **Hue** comes from rectangles of pure material in photographs. **Lightness** cannot: nobody knows the exposure. It is set from something of known albedo in the same picture where there was such a thing, or from physicallybased.info, else from the usual range for that kind of stone or earth. Each JSON says which in `notes`, and how far to trust it in `confidence`.
- Outside Wikipedia and Commons most pages were seen as **extracts in search results**, not opened. Sizes marked "estimated" were judged from photographs.
- The colour in the JSON can differ from the one measured. Then `notes` says by how much and why.

## In the game

Left the old look, right the materials, at the closest zoom, enlarged 2.35 times:

![Beijing (Renaissance), Delhi (Medieval), Tikal (Medieval)](../screenshots/pbr/asia-americas-1.jpg)
![Cuzco (Medieval), Kyoto (Ancient), Honolulu (Medieval)](../screenshots/pbr/asia-americas-2.jpg)
![Sukhothai and Tenochtitlan, both Modern](../screenshots/pbr/asia-americas-late.jpg)

All five cultures are converted for eras 0 to 3. From era 4 on roofs, stone, trim, streets and palaces are; fronts of houses are not, as they wait for the brick, stucco and concrete fronts of `europe-modern`.

| | walls | roof | palace and temple | city wall | ground |
|---|---|---|---|---|---|
| East Asia 0 | (daub, fronts as before) | miscanthus thatch | rammed earth | rammed earth | trodden earth |
| 1 to 3 | timber, lattices, lime plaster | grey tube tiles | lacquered halls; yellow tiles for the palace, green for temples from era 2 | grey brick | slabs |
| South Asia 0 | mud and dung plaster | thatch | fired brick | brick | alluvial earth |
| 1 to 3 | lime plaster, balconies, arcades | half-round clay tiles | buff sandstone | red sandstone | red earth, slabs |
| Mesoamerica 0 to 3 | adobe under lime | palm thatch | limestone, lime stucco | limestone | lime floor |
| Andes 0 to 3 | fieldstone in clay | ichu thatch | fitted andesite | limestone like Sacsayhuaman | flags |
| Oceania 0 to 3 | plaited blinds | sugarcane thatch | basalt, dry | palisade | crushed coral |

Models without a number in their name (walls, most temples and palaces) are made once and serve eras 1 to 3. So row "1" of the table has to hold what is typical for all three, such as Inca masonry before there were Incas.

### What was learned on the way

- **A roof photographed whole is too dark as a base colour.** Its median has the shadows between rows in it, and the patch adds them again. Base colours of tiles and thatch are therefore lighter than measured; `notes` says by how much.
- **Who owns a shared patch matters.** The atlas bakes a patch with one material. That was the first by the alphabet, so green glaze tinted all grey roofs, and a glossy owner kept the others from being matt. `atlas.py` now takes the most neutral and roughest one.
- **Moss in all joints turns a roof green.** Pale lichen in patches does not.

### Strong and weak, beside Mount Fuji

- **Strong:** roofs. Tube tiles, clay tiles and thatch have rows that catch the light, and no longer look alike. Inca walls read as fitted blocks, the walls of Delhi and Beijing as courses.
- **Weak:** the shapes are the old ones. Eaves are paper-thin, ridges flat, thatch has no depth. That is now what holds these cities back most; `NEEDED-PATTERNS.md` lists what the graphics session could add.
- **Weak:** the modelled fronts hardly show, as the sun stands behind them and eaves cover them.
- **Weak:** some stones in the shade are nearly black, the basalt platforms of Oceania and the palace of Cuzco above all.
- **Weak:** one culture style covers many peoples: Japanese, Chinese and Korean houses share a front, Siam has Indian walls.
- **Old look still:** touches such as pagodas and stupas, wonders, coloured plaster (painted beams, red temple walls), and fronts from era 4.
- **At the usual zoom** little of this is to be seen, and colours stay the same. That is what was wanted, but it also means the gain is for those who zoom in.
- **Not seen:** any of it on a phone.


## East Asia, eras 0 and 1, and its thatch, earth and timber

Only Wikipedia and Commons were opened. All other links were read as search excerpts, not as full pages. "Est." = my estimate from photographs.

### Era 0, Ancient (to 500 BC)
| Part | Made of |
|---|---|
| House walls | Wattle and daub, or rammed earth on the loess [1][2]. Japan: pit house, no real wall, only a low clay kerb [P2] |
| House roof | Thatch down to the ground. Jomon pit houses: thatch, bark or earth are all used in reconstructions [3], and thatch is not proven [4] |
| Trim, doors | Split and adzed timber. No saws even in the Yayoi period [5] |
| Palace, civic | Timber hall on a rammed earth platform, earth walls [1]. Thatch first. Composite tiles existed by 2400-2200 BC on the Loess Plateau, in red clay [6]. Zhou grey tile for the top rank only (UNVERIFIED date of spread) |
| Temple | As the palace; no stone temple |
| Fortification | Rammed earth, 8-10 cm layers, 3-20 cm recorded, at Zhengzhou (Shang) [1]. Japan late in the era: ditch, bank and paling |
| Street, plaza, market | Packed earth |
| Road, bridge, harbour | Earth road, timber beam bridge, timber or earth landing (est.) |
| Farm building | Raised granary on posts, plank walls, thatch [5][P1] |

### Era 1, Classical (500 BC-500 AD)
| Part | China | Korea | Japan | North Vietnam |
|---|---|---|---|---|
| House walls | Rammed earth, daub; white or ochre coat for the better off (est.) | Earth and straw on sticks [2] | Pit house, or raised plank house | Bamboo and daub, stilt house (UNVERIFIED) |
| House roof | Thatch; grey tile in towns for offices and rich houses | Rice straw or reed thatch [2]; rough bark in the hills [P5] | Miscanthus thatch | Thatch or palm (UNVERIFIED) |
| Palace | Timber frame, red or vermilion posts (UNVERIFIED), tile, rammed platform: 15 m thick at the Weiyang Front Hall [7] | Same, smaller | Raised timber hall, bare wood, thatch | Tiles and bricks found at Co Loa [8] |
| Fortification | Han Chang'an wall of rammed earth, 12-16 m wide at the base, 12 m high (another source 8 m) [7][9]. Western limes: 15 cm reed and tamarisk fascines between 7.5-10 cm of clay and gravel [10] | Earth or stone walls | Palisade, ditch, watchtower [P1] | Co Loa: ramparts up to 12 m high, 25 m wide at the base [8] |
| Street | Packed earth; main avenues 45 m wide [9], tree strips between lanes, ditches | Earth | Earth | Earth |
| Paving | Square grey tiles in palaces [7] | | | |
| Tomb | Grey brick vault, average brick 40 x 20 x 5 cm [11]; hollow bricks about 1.1 m long [12] | Brick at Lelang | Earth mound | Brick vaults of Han type [13] |
| Gate towers | Timber and tile on earth; Sichuan copies in red sandstone [P7] | | | |

### Weathering
- **Rammed earth**: the seams go first, so old walls show horizontal ledges; the foot is undercut, gullies run from the top [P3]. A new wall is nearly flat.
- **Thatch**: gold when new, then grey-brown, black when wet, moss on the shady side. Japanese miscanthus lasts 20-30 years [14]; Korean straw is renewed every year over the old layer [2], so the eave shows a pale top over a dark underside [P4].
- **Bare wood**: silver in the sun, orange-brown under the eave; one building shows both [P6].
- **Vermilion**: chalks and turns pink; red lead darkens in air [15]. **Red ochre** just wears off.
- **Grey tile**: moss at the eave and in the pans, slipped eave tiles.
- **Han brick**: rounded arrises, tan from earth; tone varies from near-black to pale grey.

### Typical combinations on one building
1. Yayoi granary: silvered planks and posts, grey-brown thatch, pole ridge, packed earth [P1].
2. Pit house: dark thatch to the ground, tan clay kerb, pole ridge [P2].
3. Korean farmhouse: ochre earth walls, dark posts on field stones, roped straw [P4].
4. Han mansion (est.): earth outer walls with a tile coping, grey tiled hall, red posts, earth or white panels, grey floor tiles.
5. Han city gate (est.): raw rammed earth wall, timber tower, grey tile.
6. Shrine in the Ise manner: unpainted hinoki, thatch, gilt metal ends; its first rebuilding is dated 690, so for era 1 it is a later form of the Yayoi granary.

### Drawn wrong
- Brick-faced Great Wall and city walls. Only about 125 brick city walls are counted for the 1st-14th centuries [16]; before that and mostly after it is bare earth.
- Swept-up roof corners. Han stone towers show straight slopes and nearly level eaves [P7].
- Yellow or green glazed tile, white lime on every house, sawn regular boards, painted shrines and red torii in Japan before Buddhism.
- Tile on ordinary houses. Japan has no tile before the Asuka period; its first tiles were reddish, not grey [17].
- Smooth curved cypress bark roofs: a later court fashion. Use rough bark slabs with poles and stones [P5].
- Rammed earth painted with bold coloured stripes: the colour hardly changes, the relief makes the lines.

### Geometry needed
- Thatch: 35 cm thick, up to 90 cm at the eave [18]; model the cut eave, a soft ridge and ridge poles.
- Earth wall: battered body, real ledges of 1-3 cm when old (est.), coping.
- Tile: real rows, round tile ends 18-19 cm across (excerpt), built-up ridge, rafters below. The roof looks dark mainly through shadow between the rows, so keep the base colour mid-grey.
- Plaster panels set 2-5 cm behind the posts (est.).
- Posts on stones or sunk in the ground; raised floors clear of the ground by 1-2 m (est.).
- Platform: in eras 0-1 rammed earth with post stones. Full stone slab facing, as at Horyu-ji, is era 2.

### Colours and how far to trust them
Hue is from the median of the photographs. Lightness is anchored firmly in two cases only:
- **Soils**: dry clay 0.15-0.35 [19], bare Loess Plateau soil 0.20 (excerpt).
- **Han grey brick**: compared with pale neutral plinths in the same photograph, taken as 0.6 (an assumption). This gives 0.07-0.42; base 0.20.

Thatch, wood, tile, stone, bark, bamboo and paint have estimated lightness. Red ochre has no photograph; bamboo has only a smoked indoor pole. The Horyu-ji roof and the two tomb vaults were unusable for tile and brick hue (shade, lamp light), and the Han granary picture is strongly graded.

Dropped or changed: thatch and bare timber are each split in two, red ochre is separate from vermilion. Stone facing is kept but belongs mostly to era 2.

### Sources
1 https://www.ancient-history-sites.com/?p=133304 ; https://en.wikipedia.org/wiki/Rammed_earth
2 https://en.wikipedia.org/wiki/Choga_(architecture)
3 https://sannaimaruyama.pref.aomori.jp/english/about/restored-pit/
4 https://exarc.net/ark:/88735/10599
5 https://www.pref.tottori.lg.jp/292970.htm
6 https://www.nature.com/articles/s41598-023-35299-x
7 https://www.ancient-history-sites.com/sites/weiyang-palace/ ; https://travelchinaguide.com/attraction/shaanxi/xian/weiyang-palace-site.htm ; https://en.wikipedia.org/wiki/Chang%27an
8 https://en.wikipedia.org/wiki/C%E1%BB%95_Loa_Citadel
9 https://en.chinaculture.org/library/2008-01/15/content_39349.htm
10 https://faculty.washington.edu/dwaugh/CA/cities/dunhuang/yumen1.htm
11 https://www.lcsd.gov.hk/CE/Museum/History/en_US/web/mh/about-us/lei-cheng-uk-han-tomb.html
12 https://artmuseum.princeton.edu/art/collections/objects/42732
13 https://vietnamnet.vn/en/inside-a-1-800-year-old-tomb-discovered-beneath-a-school-in-vietnam-2567940.html
14 https://www.mlit.go.jp/tagengo-db/en/R5-00133.html
15 https://projects.mcah.columbia.edu/jaanus/ (entries shu, bengara, taisha, entan)
16 https://www.ncbi.nlm.nih.gov/pmc/articles/PMC6430406/
17 https://www.mlit.go.jp/tagengo-db/en/R3-00165.html
18 https://projects.mcah.columbia.edu/jaanus/record/kayabuki
19 https://www.scribd.com/document/500179760/Albedo-Bueno

Photographs (Commons, in photos/eastasia-early): P1 Yoshinogari1, P2 YoshinogariDwellings, P3 JiayuguanWall, P4 Hahoe Folk Village panoramio, P5 Korea-Samcheok-Gulpijip, P6 Naiku 04, P7 Gao Yi Que2.

## East Asia, eras 2 and 3

Opened: Wikipedia "Forbidden City", Commons photographs. All other links were read as search excerpts only. "Est." = my estimate from photographs. [P..] = photograph, page links in the JSON.

### Era 2, Medieval (500-1450)
| Part | China | Korea | Japan |
|---|---|---|---|
| House walls | Rammed earth or daub; brick rare before Ming (UNVERIFIED) | Earth infill in timber frame (est.) | Boards, daub |
| House roof | Thatch, grey tile for the better off | Thatch; grey tile for the elite; bark in hills | Thatch, boards with stones |
| Trim, doors | Red, black or bare timber, lattice and paper | Bare timber, paper | Bare timber, shoji [12] |
| Palace, temple | Red columns, painted beams, grey or glazed tile (glazed tile standardised under Song [5]) | Dancheong, grey tile, granite base | Bark, shingle [P] or grey pan-and-barrel tile; gold over lacquer at Kinkaku-ji [13] |
| Fortification | Rammed earth; brick facing general from Ming [1] | Rough granite | Earth bank, ditch, palisade (UNVERIFIED) |
| Street, plaza | Earth; brick or slabs on axes | Earth, sand | Earth, gravel |
| Bridge, harbour | Stone arch or timber; stone steps | Granite slab or arch | Timber |
| Market, farm | Timber stalls; earth, thatch | Same | Same |

Hanoi: red unglazed tube tiles (about 39 cm) and brick under the Ly and Tran [16]; yellow and green glazed dragon tiles in the early Le palace [17].

### Era 3, Renaissance (1450-1750)
| Part | China | Korea | Japan |
|---|---|---|---|
| House walls | North: grey brick. Anhui, lower Yangtze: limewash over brick | Earth and lime infill, stone foot | Daub or boards; fireproof plaster storehouses, later with namako base [11] |
| House roof | Grey tile, thatch in villages | Thatch; giwa for the elite | Thatch, boards; tile spreads to commoners from the middle of the Edo period [14] |
| Palace | Yellow glaze, red wall, caihua, marble terrace [1] | Smoked giwa, dull green dancheong, granite | White shikkui, smoked tile, black timber, gold inside |
| Temple | Grey or glazed tile; all-blue roof at the Temple of Heaven only from 1751 [6] | As palace | Tile or bark |
| Fortification | Brick skin, rammed core, lime mortar [1][3] | Coursed granite | Battered dry granite [P], dark andesite at Edo [15] |
| Street, plaza | Brick, slab axis | Sand ground, rough granite slabs in the throne court [9] | Earth, gravel, stone steps |
| Bridge, harbour | Marble or limestone arches; stone quays | Granite arches [P] | Timber decks, stone quay walls |
| Market, farm | Brick and tile shops; earth barns | Thatch | Wooden lattice shops; thatch |

Lhasa: whitewashed rough stone, walls up to 5 m thick at the foot [18], dark red tamarisk-twig frieze (weak source), black window frames, gilt roofs.

### Sizes worth copying
- Great Wall brick 37 x 15 x 9 cm; gate brick 47 x 21 x 12; square 37 x 37 x 9 [2]. Nanjing 40 x 20 x 10 [4].
- Japanese one-piece tile, modern standard: 305 x 305 mm, shows 265 x 237 [7]. Museum piece 300 x 282 x 18 mm [8].
- Glazed roofs: Song lapped 40 %, Qing 70 % [5].
- Forbidden City wall: 7.9 m high, 8.62 m at the base, 6.66 m at the top [1].
- Osaka giant stone: 11.7 x 5.5 m, 0.7-0.9 m thick [10].
- No readable source for: joint widths, giwa and liuli classes, namako tile, Korean slabs. These are estimates in the JSON.

### Weathering
- **Smoked tile**: the silver carbon skin wears off crowns and rims, showing a browner body; lichen on crowns, moss in pans [P].
- **Glazed tile**: keeps its colour; the glaze peels at lower lips and bares a buff body. Replaced tiles look more saturated.
- **Grey brick**: old Great Wall faces turn ochre; below copings come black runs and white bloom [P]. Spalling leaves the joint standing.
- **Red wall**: fades to salmon, grey splash band at the foot. Recipe red earth, sticky rice, alum 100 : 7.5 : 5 [19].
- **Shikkui**: hairline cracks from window corners, ochre tide line, black algae foot [P]. Himeji, replastered in 1964, was grey by the early 2000s [20].
- **Huizhou wash**: warm cream; peels in patches to brick [P].
- **Columns**: the sunny side chalks pink; flakes show the grey ash ground. Painted beams get dusty, not streaky.
- **Marble**: black crust under rails, soft carving [P].
- **Gold**: does not tarnish; wears through to black lacquer.
- **Tibetan wash**: thrown on every autumn, so thick runs and splashes [18].

### Typical combinations on one building
1. Forbidden City hall: marble terrace, red columns, blue-green-gold band in shade, yellow roof; brick court with a pale slab axis.
2. Beijing courtyard house: grey brick, grey tile, red or black door, lattice and paper.
3. Huizhou house: cream-white wall, stepped gable with a thin dark tile coping, small windows, stone foot.
4. Korean hall: rough granite terrace, brick-red columns, dull green eaves with pink, dark grey roof with pale ridge.
5. Japanese castle: curved buff granite base, white walls and plastered eaves, silver-grey tile.
6. Kura: dark tile grid with fat white joints below, white above, black lattice beside.
7. Potala: battered white mass, trapezoid black windows, dark frieze, red centre block.

### Commonly drawn wrong
- Lemon-yellow roofs. Crowns are amber and laps dark: orange-gold at a distance.
- Yellow glaze, or red walls, on ordinary houses. Towns are grey, cream and brown.
- Korean roofs in colour. Giwa is grey; the colour is under the eaves.
- Chinese blue-and-gold beams used for Korea, whose field colour is dull green.
- Black Japanese roofs. Smoked tile is mid-grey with a soft sheen.
- White castles with white roofs: only the plaster at the tile joints is white [20].
- Vertical, even castle walls. They curve and lean, with long-and-short corners.
- Orange-red fired brick. Chinese brick is grey.
- Namako walls and wavy one-piece tiles in era 2; both are late.
- Kinkaku-ji all gold: the ground storey is timber and plaster [P].
- Sharp pagoda-like roof curves everywhere. Northern Chinese eaves are nearly straight except at corners.

### Geometry the modeller must supply
- Roof: sagging slope, lifted corners, tall ridge with end ornaments, hip ridges, eaves row of discs and pendants. Barrel rows run straight down, never staggered.
- Eaves: two rafter tiers and bracket sets. The dark gap under the eaves is what makes the roof read.
- Terraces with balustrade posts and spouts; column base stones.
- Walls: coping with its own small roof, batter, string course, arch rings, merlons.
- Castle stone: silhouette curve and corner stones; relief of 2-10 cm per stone.
- Namako joints 3-4 cm proud (est.); lattice set well behind the eaves line.
- Tibetan batter, projecting caps, frieze band 0.5-1 m (est.).

### Sources
1 https://en.wikipedia.org/wiki/Forbidden_City
2 https://artsandculture.google.com/story/XQWhK0k_ZKq6Ug
3 https://link.springer.com/article/10.1186/s43238-022-00047-z
4 https://news.ycwb.com/2024-04/30/content_52656886.htm
5 https://en.wikipedia.org/wiki/Chinese_glazed_roof_tile
6 https://dome.mit.edu/handle/1721.3/150414
7 https://www.try110.com/archives/010/smart05.pdf (one of several catalogue pages returned; exact page not confirmed)
8 https://museumcollection.tokyo/en/works/6505233
9 https://www.koreatimes.co.kr/amp/lifestyle/koreanheritage/20151004/gyeongbokgung-palace-main-palace-of-joseon-kingdom
10 https://www.mlit.go.jp/tagengo-db/en/R1-01757.html
11 https://projects.mcah.columbia.edu/jaanus/node/2172
12 https://en.wikipedia.org/wiki/Shoji
13 https://www.worldhistory.org/Kinkakuji/
14 https://www.adfwebmagazine.jp/en/?p=167503
15 https://gov-online.go.jp/eng/publicity/book/hlj/html/202110/202110_01_en.html
16 https://baotanglichsu.vn/en/Articles/3188/16798/architectural-decorative-materials-in-the-ly-and-tran-dynasties-in-11th-14th-centuries-part-1.html
17 https://archaeology.org/news/2018/04/20/180420vietnam-imperial-citadel/
18 https://chinahighlights.com/lhasa/potala-palace-facts.htm ; wash: https://www.globaltimes.cn/page/202510/1347006.shtml
19 https://www.thepaper.cn/newsDetail_forward_32484366 (article not opened; recipe seen in a search excerpt, page attribution not confirmed)
20 https://www.mlit.go.jp/tagengo-db/common/001546283.docx ; https://himejicastle.jp/en/guide/history

Unsourced table cells are general knowledge, not checked.

## South Asia, eras 0 and 1, and village building

Details, colours, photographs and build-up: `southasia-early.json`. (e) = estimated or general knowledge, not verified. Numbers in brackets are links below; facts from sites other than Wikipedia and Commons were read only as search excerpts.

### Era 0, to 500 BC: Indus cities, then Vedic villages
| Part | Made of |
|---|---|
| House walls | Mud brick in most towns; fired brick in quantity only about 2600-1900 BC at Mohenjo-daro and Harappa. Ratio 1:2:4, typically 7x14x28 cm, both mud and fired [1][2][3]. Mud mortar. Kutch (Dholavira): coursed stone below, mud brick above (e) [4] |
| House roof | Flat: timber beams, reeds, mud (e). Villages: thatch |
| Trim, doors | Timber; plain openings, often on side lanes [3] |
| Civic | Great Bath: bricks fitted on edge in gypsum, bitumen behind [5] |
| Temple | None identified; do not invent one |
| Fortification | Mud-brick mass, brick or stone facing; Dholavira gate in stone with large yellow blocks [4] |
| Street | Trodden earth, NOT paved; covered brick drain down the middle of main streets [3] |
| Plaza, market | Earth; brick-on-edge floors in baths and yards |
| Harbour | Brick basin (Lothal) (e) |
| Farm | Mud, wattle, thatch |

After 1900 BC brick cities end: mud, wattle and thatch, timber palisades (e).

### Era 1, 500 BC-AD 500: Maurya, Sunga, Satavahana, Kushan, Gupta; Sri Lanka
| Part | Made of |
|---|---|
| House walls | Ganges: mud, wattle, timber; brick for the rich (e). Taxila: rubble, repaired in diaper masonry [6]. South: brick about 36x24x7 cm (Keeladi) [7] |
| House roof | Thatch; grooved clay tiles in the Tamil south [7]; flat earth roofs in Gandhara (e) |
| Trim | Teak and sal posts, railings, horseshoe gables (known through stone copies) [8] |
| Palace | Polished Chunar sandstone columns, timber above (Pataliputra) (e) |
| Temple, stupa | Core of large brick: 42x26x8 cm [9]; 49.5x36.8x6.4 at Sarnath [10]; Gupta temple 45.7x22.9x7.6 [11]. Sanchi: sandstone casing [12]. Sri Lanka: brick, clay slurry, lime plaster [13]. Gandhara: stone with stucco |
| Cave temple | Deccan trap; the original teak ribs survive at Karla and Bhaja [8] |
| Fortification | Pataliputra: timber palisade, 137 m excavated [14]. Arthashastra: earth rampart 6 dandas high, twice as broad, brick parapets [15]. Sirsukh: rubble, diaper face, 6 m thick or more [16] |
| Street, road | Earth; stone only in sacred precincts (e) |
| Bridge, harbour | Timber; brick or stone steps (ghat) (e) |
| Market, farm | Bamboo, mat, thatch |

**Gandharan masonry dates** [6]: rubble 2nd c. BC-1st c. AD; small diaper 1st-2nd; large diaper 2nd-3rd; semi-ashlar 2nd-5th. They overlap.

### Village crafts, all eras
| Craft | Where and how |
|---|---|
| Mud wall | Cob lumps stacked in 2-3 layers; walls about 45 cm in one Himalayan example [17] |
| Lipai | Clay, dung, husk in several thin coats [18]. Grey-buff on alluvium (Dinajpur), ochre in Odisha, red-brown among the Warli. White drawing and a red dado on top |
| Thatch | Rice straw 2-3 years (one table: 6) [19]; slope about 45 degrees [20]. Bengal: curved ridge |
| Nipa shingle | 1.22 m long, 7.5 cm end lap, bamboo splits 30-40 cm apart, slope 40 degrees, 6 cm eave batten [21]; 3-10 years. Coconut 1-2, or 5-8 if thick [19][22] |
| Bamboo mat | Strips 1-4 cm, twill, held by half-bamboo battens every 0.5-0.6 m (photo); mud-coated in Assam [18] |
| Stilt house | Posts of timber or bamboo, split-bamboo floor; floor 1-2.5 m up (e) |

### Weathering
- Indus brick: salt from rising groundwater powders the foot [3]. This is a *ruin* look; a living city needs little of it. Pictures also show a conservation coat of mud, paler than brick.
- Limewash: grey-black algae on top and rings; neglect exposes brick and grass.
- Mud: rounded edges, splash line 20-50 cm, moss on the plinth in monsoon, patches renewed yearly.
- Thatch and nipa: gold or brown and glossy when new, then matt grey; ridge fails first.
- Red laterite stains the lowest 30-50 cm of anything pale.
- Chunar: shaft stays smooth and ochre, capital greys.

### Typical combinations
- Indus house: fired brick or mud coat, flat earth roof, brick-on-edge bath, earth lane with drain.
- Mauryan city: earth rampart, timber palisade, thatched timber houses, one polished pillar.
- Anuradhapura: white dome, stone terrace and kerbs, orange-red brick where unplastered.
- Sanchi in use: lime-plastered dome with bare sandstone railings and gates.
- Bengal hut: grey clay wall, red dado, curved straw roof, earth yard.
- Odisha hut: ochre half-height verandah wall, posts, low roof.

### Commonly drawn wrong
1. Sanchi as a bare stone dome in use: it was plastered (e).
2. Mauryan polish on all stone: it is Mauryan only.
3. Paved Indus streets, or a uniform orange brick. Brick is dusty brown-pink.
4. One "mud" colour: three families exist (grey-buff, ochre, red-brown).
5. Permanently golden thatch.
6. Domed or arched Hindu buildings before AD 500; use flat lintels, corbels and horseshoe gables.
7. Diaper masonry visible on a finished Gandharan stupa: stucco covered it.
8. Yellow cloth band and bright paint at Ruwanwelisaya are modern.

### Geometry the materials need
- Brick: 7 cm courses, 1 cm joints; wall tops and brick-on-edge in real geometry; battered walls.
- Stone stupa: flat stones 6-18 cm high, each with its own colour and a dark 2-4 cm deep joint. Colour variation *per block* is what makes it Sanchi.
- Thatch: eave 15-25 cm thick, soft ridge roll, shadow beneath; never a thin sheet.
- Nipa: saw-tooth courses every 8-15 cm (e), slits between blades.
- Mud: corners of 3-10 cm radius, wall flowing into plinth; no sharp edges.
- Bamboo: weave relief 2-4 mm, dark gaps, battens proud of the mat.
- Dome: three basal rings, square harmika, ringed spire.
- Columns at Karla: pot base, eight sides, bell, animals; ribs are separate timbers.

### Gaps
Sri Lankan brick sizes, timber sizes at Bulandi Bagh, diaper block sizes, early tile sizes and Munsell values of brick were not found. No albedo was measured anywhere: every lightness is anchored or judged, as stated per entry. Pictures of Karla, Taxila and the lane at Mohenjo-daro are strongly processed.

### Sources
1 https://www.harappa.com/content/bricks-and-urbanism-indus-valley-rise-and-decline
2 https://arxiv.org/pdf/1303.1426
3 https://whc.unesco.org/document/227079
4 https://es.scribd.com/document/161775679/Excavation-Site-Dholavira-Archaeological-Survey-of-India
5 https://www.harappa.com/content/great-bath-mohenjo-daro-c
6 https://www.worldhistory.org/image/3898/construction-methods-in-ancient-taxila ; https://www.carc.ox.ac.uk/XDB/DMS/%7B1D20459F-3991-4402-81B7-F30B2DA04B35%7D.pdf
7 https://keezhadi.tamilheritage.org/wp-content/uploads/2018/06/Amarnath-keezhadi-excavation-p2.pdf
8 https://en.wikipedia.org/wiki/Chaitya ; https://en.wikipedia.org/wiki/Karla_Caves
9 https://ancientpages.com/?p=69025
10 https://www.wisdomlib.org/history/essay/stupas-in-odisha-study/d/doc1149374.html
11 https://en.wikipedia.org/wiki/Bhitargaon
12 https://en.wikipedia.org/wiki/Sanchi
13 https://en.wikipedia.org/wiki/Jetavanaramaya
14 https://en.wikipedia.org/wiki/Bulandi_Bagh
15 https://archive.org/download/kautilyasarthash00sham/kautilyasarthash00sham.pdf
16 https://www.livius.org/place/taxila/taxila-photos/taxila-sirsukh/
17 https://www.slideshare.net/slideshow/mud-housing/231119140 ; https://www.slideshare.net/AnkitShah323/mud-housing
18 https://www.wisdomlib.org/hinduism/essay/vernacular-architecture-of-assam/d/doc1085413.html
19 https://www.scribd.com/doc/36493797/Biomass-Roofing-Materials
20 https://www.archdaily.com/962225/roofing-systems-for-bamboo-buildings/
21 https://www.sheltercluster.org/sites/default/files/docs/Key%20Messages%20Nipa%20V1.1.pdf
22 https://journal.coconutcommunity.org/index.php/journalicc/article/download/238/202

## South and Southeast Asia, eras 2 and 3

24 materials in `southasia-high.json`. Most linked facts were read as search extracts, not full pages. **GK** = general knowledge, no source opened; treat as UNVERIFIED. Sizes marked "estimated" in the JSON come from photos.

### Era 2, Medieval (500-1450)

| Part | Made of |
|---|---|
| House walls | mud, bamboo or timber (GK; take them from the early South Asia cell); Jaisalmer yellow stone [1]; Nepal brick in mud mortar [2] |
| House roof | thatch; half-round country tile in India (GK); jhingati tile in Nepal [3] |
| Trim, doors | dark carved timber, strongest in Nepal and Gujarat (GK) |
| Palace | timber halls on stone or brick bases in Siam, Burma, Java, Khmer lands (GK) |
| Temple | Khajuraho buff sandstone (GK); dry granite at Thanjavur [4]; khondalite, chlorite frames and laterite core at Konark [5]; Khmer grey-green sandstone over laterite [6], pink at Banteay Srei [7]; Java andesite [8]; Bagan brick with clay or lime mortar and stucco [9]; white marble at Dilwara [10]; brick with blue tile and timber beams at Multan [11] |
| Fortification | laterite (Khmer), dry yellow stone (Jaisalmer [12]), granite (south) |
| Street | earth (GK); brick paving in Nepal [13] |
| Plaza, causeway | stone slabs, laterite steps |
| Bridge | laterite corbel arches on Khmer roads [14] |
| Harbour | timber piles and earth (GK) |
| Market, farm | timber posts, thatch, mud (GK) |

### Era 3, Renaissance (1450-1750)

| Part | Made of |
|---|---|
| House walls | Delhi: many of earth and straw, some lime-coated, few of brick or stone [15]; lakhauri brick under lime plaster in Mughal towns; laterite in Goa and Kerala; tuff or brick stone houses in Manila, 600 by 1645 [16] |
| House roof | thatch; country tile; clay tile in Manila [16]; flat lime terrace in north India (GK) |
| Trim, doors | carved timber; red sandstone brackets; cusped plaster arches |
| Palace | red sandstone on brick core (Agra [17]), plaster or marble under Shah Jahan; polished lime plaster at Udaipur |
| Temple, mosque, tomb | brick core with marble or sandstone facing, iron dowels and clamps [18]; granite base with brick and stucco tower in the Tamil country; brick and white stucco, gilded spires in Siam and Burma; dachi brick and sal timber in Nepal [13] |
| Fortification | red sandstone (Delhi, Agra); granite (Hampi); laterite (Malacca); tuff (Manila, from 1590, about 2.4 m thick and 6.7 m high [19]); brick (Ayutthaya, GK) |
| Street, plaza | earth; lakhauri on edge in herringbone; brick in Nepal; slabs at palaces |
| Bridge | brick or stone arches with lime plaster in Mughal lands (GK) |
| Harbour | stone ghats on rivers, timber jetties (GK) |
| Market, farm | arcades of plastered brick near palaces; otherwise posts, thatch, mud (GK) |

### Sizes that matter

- **Laterite and Khmer sandstone:** thickness about 0.45 m before Angkor Wat, 0.25 m in the late Bayon period [14]; resthouse blocks 0.46-0.56 m wide and 0.27-0.39 m thick [20]. Modern Indian laterite block: 0.39 x 0.22 x 0.175 m.
- **Lakhauri:** 0.18-0.19 x 0.11-0.125 x 0.02-0.03 m in Shah Jahan's time [21]. In Lucknow bed joints are 0.02-0.03 m and head joints 0.01-0.02 m, so mortar is as thick as brick [22].
- **Dachi:** 0.21 x 0.105 x 0.05 m, trapezoid section, so the face joint almost vanishes [2]; glossy and darker red [23].
- **Bagan:** early 0.435-0.50 x 0.21-0.26 x 0.06-0.09 m, later 0.35-0.40 x 0.20 x 0.05-0.06 m. Ayutthaya: none found.
- **Jhingati:** about 0.178 x 0.089 x 0.013 m today, older ones smaller [3].
- **Siam glazed tile:** one museum piece 0.213 x 0.120 x 0.033 m [24].
- **Shwedagon plates:** mostly given as about one foot square; rivets, bolts or wires, sources differ [25].
- **Hampi gate piers:** blocks average 2 m high [26].

### Weathering

- **Wet tropics (Angkor, Java, Siam, Kerala, Manila):** black film on every upward face, roof and ledge; pale lichen on walls; moss in pits and joints. Under overhangs the stone stays clean. This light and dark banding is the strongest cue.
- **Dry north (Jaisalmer, Agra):** little black. Dust on ledges, rounded corners, flaking near damp ground, streaks only under spouts.
- **Laterite** hardens in air [27], darkens, and its pits deepen.
- **Khondalite** rots in place: 7-8% porosity, altered garnet [28]. **Granite** only changes colour.
- **Stucco** leaves corners and plinths first. **Gold** turns brown-red where the leaf wears. **Marble** yellows in hollows.

### Typical combinations

1. Khmer: laterite foundation, core and enclosure wall; sandstone skin; stone roof carved as tiles.
2. Mughal: lakhauri core; red sandstone with buff bands or white marble lines; white dome; slab court.
3. Tamil: granite base and first storey; brick and stucco tower above.
4. Siam: white stucco over brick or laterite; timber roof in stacked tiers; orange tile with coloured border; gilt finials.
5. Nepal: dachi face, black timber band, jhingati on deep eaves, brick plinth.
6. Multan: orange-tan brick, dark timber beams, turquoise strips, white lime dome.

### Commonly drawn wrong

- Temples in use shown as ruins. Bagan and Ayutthaya were plastered; Borobudur was reportedly white and painted [29]. Clean plaster is right for a living city.
- Angkor in one flat grey or one flat black. It is grey-green, buff and pink with black tops.
- Every Indian fort pink-red. Fatehpur Sikri yard walls mix red, buff and yellow stones; Jaisalmer is yellow; the south is honey-grey.
- **Bright gopurams in the Middle Ages.** Figures in stucco belong to Vijayanagara and Nayaka towers; today's towers are repainted about every 12 years [30]. Cinnabar and hematite reds are analysed on Tamil painted stucco, not on gopurams [31]. I found no dated proof for today's saturated scheme, and one source calls it recent. Era 2: bare granite or lime white. Era 3: muted red, ochre, white.
- Glazed tile on every Siamese roof. One Ayutthaya site says halls mostly had unglazed clay tile; yellow glazed tile was rare and perhaps imported [32]. The measured orange and blue scheme is from Bangkok, after 1782.
- Mangalore interlocking tile: 19th century (GK).
- Flower inlay over whole walls: it sits on dados and arch corners.

### Geometry needed

Model all of these; texture cannot carry them:

- **India north:** chajja eaves 0.6-1.2 m out on brackets, merlons, jharokha balconies, chhatri domes, cusped arches.
- **India south:** moulded plinth, pilasters, storeys with niches and barrel roof.
- **Khmer and Java:** stepped plinths, redented corners, corbel roofs, pediments, bell stupas.
- **Siam and Burma:** redented brick bodies, bell and ring spires, stacked roof tiers with white ridges, horned finials.
- **Nepal:** struts at 45 degrees, eaves 1-2 m, windows with lugs let into the wall.
- **Forts:** batter, round bastions (Jaisalmer), string roll (Manila).

Pattern scale: laterite pits 1-4 cm, lakhauri stripe 4-5 cm, Siam tile row 8-10 cm: below about 10 cm these blur at city view, so keep their average colour right.

### Changes to the wanted list

- Added: sa-sandstone-banteay-srei and sa-sandstone-jaisalmer (hue clearly different), sa-stucco-aged, sa-tile-nepal-jhingati, sa-tuff-manila.
- Dropped: sa-jain-white, merged with Makrana marble.

### Colour confidence

Stone lightness is an assumed mid-range: no published albedo was found for these stones. Firmer anchors: marble, brick and gold from physicallybased.info; Siam tile against the white roof band in the same photo; Multan tile against its brick. Weakest: jhingati (purple cast), gopuram paint, chlorite, green glaze.

### Sources

[1] https://en.wikipedia.org/wiki/Jaisalmer_Fort
[2] https://nepjol.info/index.php/kjse/article/download/69269/52867/202428
[3] https://globalinch.org/?p=1314
[4] https://archeyes.com/brihadisvara-temple-a-masterpiece-of-south-indian-dravidian-architecture/
[5] https://www.worldhistory.org/Konarak_Sun_Temple
[6] https://en.wikipedia.org/wiki/Laterite
[7] https://en.wikipedia.org/wiki/Banteay_Srei
[8] https://www.worldhistory.org/Borobudur
[9] https://www.ncbi.nlm.nih.gov/pmc/articles/PMC11396232/ (sizes: Cambridge chapter in the JSON)
[10] https://en.wikipedia.org/wiki/Dilwara_Temples
[11] https://en.wikipedia.org/wiki/Tomb_of_Shah_Rukn-e-Alam
[12] https://www.thestar.com.my/lifestyle/travel/2024/07/18/what-lies-within-the-walls-of-india039s-historical-fort-city-jaisalmer
[13] https://en.wikipedia.org/wiki/Nyatapola_Temple
[14] https://www.nature.com/articles/s40494-020-00383-2
[15] https://livehistoryindia.com/story/people/francois-bernier
[16] https://spafajournal.org/index.php/spafadigest/article/view/403/395 (attribution within the search extract uncertain)
[17] https://en.wikipedia.org/wiki/Agra_Fort
[18] https://www.designingbuildings.co.uk/wiki/Taj_Mahal
[19] https://museum.intramuros.gov.ph/?p=718
[20] https://www.mdpi.com/2571-9408/8/3/106
[21] https://connectingheritage.com/guidance/materials/bricks (attribution uncertain)
[22] https://lucknowobserver.com/?p=3414
[23] https://kathmandupost.com/art-entertainment/2018/02/18/the-history-of-dachi-appa-and-ma-appa-bricks
[24] https://searchcollection.asianart.org/objects/11851/roof-tile
[25] https://en.wikipedia.org/wiki/Shwedagon_Pagoda
[26] https://escholarship.org/content/qt2gj1082j/qt2gj1082j_noSplash_9fdf01ceec7bc17592774871efcb2144.pdf
[27] https://en.wikipedia.org/wiki/Laterite
[28] https://www.semanticscholar.org/paper/Decay-of-building-stones:-a-mineralogical-model-for-Raymahashay-Sharma/be5eca091409232758f30a40af15da4bf44707f3
[29] https://buddhanet.net/e-learning/history/buddhist-art/boro2.htm
[30] https://smarthistory.org/?p=25759
[31] https://www.ugr.es/~grupo179/pdf/Cardell%2006.pdf
[32] https://ayutthaya-history.com/wat-borom-phuttharam.html

## East and South Asia, eras 4 to 7

Data: `asia-late.json` (18 materials). **S** = shared worldwide set (plain concrete, asphalt, steel, glass, corrugated iron, rails, ballast). (k) = general knowledge, no source opened: UNVERIFIED. (p) = seen in a photo.

### What was built with what

#### Era 4, Industrial 1750-1900
| Part | East Asia | South and Southeast Asia |
|---|---|---|
| House walls | Japan: timber with lattice fronts [1]; charred cedar in the west (k); black-plaster shops at Kawagoe, rebuilt after the 1893 fire [2]. Fukiya: walls and lattices washed iron-red [3]. Shanghai from the later 19th c.: grey brick [4][5] | Brick under lime stucco, cream/ochre/pastel; George Town shophouses of timber, then brick, lime plaster, clay tile [6]; Chettinad shell-and-lime polished plaster [7] |
| House roof | Grey smoked tile (earlier cell); red-brown glazed Sekishu on the Japan Sea side and at Fukiya [3][8] | Mangalore tile (a dated 1868 tile is on Commons [9]); country tile; thatch in villages (k); V/U tiles in Penang [6] |
| Civic, station | Red brick in treaty ports and Meiji Japan | Mumbai: yellow Malad stone, white Porbandar limestone carving, grey basalt and red sandstone accents [10][11]. Kolkata, Chennai, Yangon: red brick with stucco, or stucco alone (k) |
| Street, plaza | Packed earth, stone flags in lanes (k) | Water-bound stone, brick-on-edge, basalt setts in Mumbai (k) |
| Bridge, harbour | Timber, stone; iron from the 1870s **S** (k) | Basalt/brick piers with iron girders **S**; stone quays (k) |
| Market, farm | Timber, tile, yakisugi sheds (k) | Cast-iron halls **S** with stone fronts (Crawford Market used Porbandar stone [11]); mud and thatch farms, earlier cell |

#### Era 5, Modern 1900-45
| Part | East Asia | South and Southeast Asia |
|---|---|---|
| House walls | Shikumen: shift from grey to red brick, both often together [4][5]; machiya continue | Shophouses with more relief, patterned floor tiles from the 1890s [6]; stucco terraces; first concrete frames (k) |
| Civic, station | Tokyo Station 1914: body brick 228 x 113 x 57 mm in Dutch bond, 7.67 million of them, outer face header-bonded in selected brick [12]. Shanghai Bund: granite (k) | New Delhi: red sandstone base, cream Dholpur above, both on the Secretariats [13]; sunshade up to 8 ft deep [14] |
| Harbour | Yokohama warehouses: 225 x 109 x 61.6 mm brick, walls about 0.70 m, 3.18 million in no. 2 [15] | Stucco or stone offices; corrugated iron sheds **S** (k) |
| Roads, bridges | Tram streets, granite setts, first asphalt **S** (k) | Howrah Bridge: aluminium paint, steel shade [16] -> **S** steel, painted light grey |

#### Era 6, Atomic 1945-80
| Part | East Asia | South and Southeast Asia |
|---|---|---|
| House walls | Danchi slabs, 1950s-70s [17]: painted concrete; Hong Kong Mark I blocks, H-plan, 5-7 storeys [18]; mosaic cladding common in Hong Kong in the 1970s-80s [19]; mortar-faced timber houses in Japan (k) | Concrete frame, brick infill, painted cement plaster, flat roof, window hoods (k)(p) |
| House roof | Glazed interlocking tiles 305 x 305 mm, 16 per m2 [20], blue/brown/black (k); flat roofs with tank rooms | Mangalore tile still usual on the west coast (p); flat concrete; corrugated sheet **S** |
| Station, plaza | Concrete platforms **S** | Kota stone or interlocking pavers are specified for main platforms [21]; platform 0.76-0.84 m above rail [22] |
| Road | Asphalt **S**, concrete kerbs 200-250 mm high [23] | Asphalt **S** with dusty unpaved edge, painted kerbs (k) |

#### Era 7, Information 1980-
East: curtain wall **S**, tiled apartment blocks (45 x 95 x 7 mm and 227 x 60 mm types sold [24][25]), painted towers, siding houses (k); new yakisugi as fashion. South: painted concrete in strong colours, glass and composite panels **S**, metro viaducts of plain concrete **S**, concrete block paving, Dholpur as thin cladding (k).

### Weathering
- **Lime stucco and painted plaster, wet tropics:** black cyanobacteria and red-orange *Trentepohlia*; growth forms streaks along damp paths, worst where drainage is poor [26][27]. In Colombo (p) the black sits on cornice tops and runs down; plants root in the cornice; flat wall fields stay fairly clean.
- **Mumbai stone (p):** domes, spires, ledges grey-black; sheltered walls stay yellow.
- **Mosaic tile:** face stays clean, sheets fall off; shaded faces less, exposed faces more [28]. Repairs do not match (k).
- **Mangalore tile (p):** salmon when new, brown-rose when old; both on neighbouring roofs.
- **Yakisugi (p):** silver-black cracked char -> brown ribbed wood. Char about 2.7 mm on a modern fir board [29].
- **Shikumen (p):** pale joints, strong brick-to-brick scatter, tan rendered door frames, cables and air conditioners.
- **Glazed kawara:** hardly changes (k).

### Typical combinations
- Shanghai lane house: grey brick + 2-5 course red bands + tan rendered door frame + red dentil course + dark shutters (p).
- Kawagoe shop: black plaster + smoked tile + massive box ridge + thick shutters [2].
- Western Japan: yakisugi below, pale plaster above, tile roof (k).
- Mumbai Gothic: buff wall + paler carving + two-tone arches + salmon tile roof + blackened domes (p).
- New Delhi: red base and sunshade, cream wall [13][14].
- Penang/Yangon/Kolkata: pastel or ochre stucco + louvred shutters + clay tile; black only on ledges.
- Indian town house 1980-: two strong paints, flat roof, black water tank, raw block side wall, bars standing up (k); raw block sides (p).

### Commonly drawn wrong
- All Japanese roofs blue. Smoked grey remains the base; blue is a postwar minority; red-brown belongs to the San'in coast.
- "Kurla stone" as grey basalt. A source calls it golden [30]; the grey is basalt used as accent and plinth. **I therefore split your id** into `sa-stone-mumbai-buff` and `sa-basalt-grey-trap`.
- Shanghai brick as pure blue or pure red: it is banded, and warm grey in sun.
- Mangalore tiles staggered like plain tiles: columns run straight, each row shows a 25-35 mm step (estimated).
- Dirt spread evenly over colonial walls. It follows water.
- Yakisugi as flat matt black: it has silver sheen and cracked cells.
- New Delhi all red: only the base is.
- Facade tile as large squares: 45 mm, invisible at map distance except as sheen and floor bands.

### Geometry the modeller must supply
Over 0.3 m, so real meshes: 0.3 m+ window reveals in brick walls 0.58-0.70 m thick [15]; five-foot way at least 1.5 m deep [6]; cornices and ledges (they carry the black); 2.4 m Delhi sunshade; Kawagoe ridge and shutters; Mangalore ridge caps in mortar and 0.6-1 m open eaves (k); balcony slots, stairs and roof tanks on danchi; window hoods, parapets and tanks on Indian houses; storey string courses and pointed arches in Mumbai.
In the material: brick and tile relief, char cells, lattice gaps (dark, not painted), stone bulge 10-30 mm (estimated).

### Changes to the wanted list
Added `ea-plaster-black-kura`, `ea-kerb-road-kit`; split Mumbai and Delhi stones in two each. Terrazzo is only a note inside `sa-kota-paving`. Bridges, harbour sheds, rails, corrugated roofs: shared set, no separate entry.

### Open points
- **Photos: 8 of 22 wanted arrived, 7 usable; 10 of 18 materials have no measured photo** and their colours are proposals from general knowledge (`confidence: low`). To redo first: Tokyo/Yokohama brick, New Delhi, Kolkata brick, mosaic tile, kawara. File names to retry: `photos/asia-late/l1.txt`, `l2.txt`.
- No published albedo found for Dholpur, Malad stone or Mangalore tile; lightness is anchored as stated per entry.
- UNVERIFIED sizes: historic Shanghai brick, Delhi and Mumbai course heights, lattice slats, kura wall thickness, danchi bays, 108 x 60 mm tile. Colonial brick: sources disagree (10x5x3 in [31], 9x4x3 in [32]).
- Most web facts come from search summaries, not from opening the page.

### Sources
[1] https://www.nippon.com/en/guide-to-japan/gu900011/
[2] https://www.mlit.go.jp/crd/city/mint/pdf/039kawagoe.pdf
[3] https://www.city.takahashi.lg.jp/site/explore-takahashi/fukiya-en.html
[4] https://www.sixthtone.com/news/1010242
[5] https://lirias.kuleuven.be/retrieve/477509
[6] https://gtwhi.com.my/wp-content/uploads/2019/04/Value-Your-Shophouse-Style_Eng.pdf
[7] https://en.wikipedia.org/wiki/Chettinad
[8] https://www.gsj.jp/data/chishitsunews/00_06_10.pdf
[9] https://commons.wikimedia.org/wiki/File:Thayyil_Tharavadu_roof_tile_manufactured_by_J._H._Morgan_%26_Sons_Mangalore_1868.jpg
[10] https://artsandculture.google.com/story/cQUBqFzBGzp0Jw
[11] https://en.wikipedia.org/wiki/Porbandar_stone
[12] https://online.bunka.go.jp/heritages/detail/584567
[13] https://en.wikipedia.org/wiki/Secretariat_Building,_New_Delhi
[14] https://www.victorianweb.org/art/architecture/lutyens/10.html
[15] https://www.city.yokohama.lg.jp/kanko-bunka/minato/taikan/asobu/spot/red-renga/hozon/renga.html
[16] https://www.business-standard.com/article/news-ians/howrah-bridge-gets-a-makeover-114021100495_1.html
[17] https://en.wikipedia.org/wiki/Danchi
[18] https://en.wikipedia.org/wiki/Mark_Blocks
[19] https://www.info.gov.hk/gia/general/202510/08/P2025100800331.htm
[20] https://www.try110.com/archives/017/ace(1808).pdf
[21] https://www.scribd.com/document/500251542/ACS-22
[22] https://infralens.in/code/IS-13180
[23] https://www.city.kawasaki.jp/530/cmsfiles/contents/0000071/71088/R07.07.block_250401.pdf
[24] https://archipro.com.au/product/nara-mosaic-series-tiento
[25] https://item.rakuten.co.jp/naireya-bekkan/lk029-hyo/
[26] https://mci.si.edu/node/1290643
[27] https://link.springer.com/article/10.1007/s13213-019-01472-9
[28] https://www.emerald.com/insight/content/doi/10.1108/02630800510635128/full/html
[29] https://bioresources.cnr.ncsu.edu/wp-content/uploads/2022/02/BioRes_17_2_2031_Ebner_GBC_Surface_Charring_Silver_Fir_Wood_Cladding_Enhanc_Yakisugi_Method_19564.pdf
[30] UNVERIFIED page: statement ('Kurla's golden stone') came from a search summary that did not say which result; likely the Deccan Herald or Asian Age article on Mumbai stone
[31] https://connectingheritage.com/guidance/materials/bricks
[32] https://en.wikipedia.org/wiki/Lakhori_bricks

## Mesoamerica, all eras

[n] = source below. **U** = UNVERIFIED (general knowledge or estimate). Material ids refer to mesoamerica.json.

### Eras
**0 Ancient (to 500 BC): Olmec Gulf coast, first villages**

| Part | Made of |
|---|---|
| House walls, roof | `me-bajareque`, `me-palm-thatch`; highlands adobe and grass thatch **U** |
| Temple, pyramid | `me-clay-pyramid`: clay and earth, no stone at La Venta; some adobe-brick platforms [1] |
| Precinct | court about 41 x 56 m fenced with basalt columns set in an adobe wall [2]; photo P1 |
| Floors | clay; serpentine mosaics, up to 485 blocks, 4.5 x 6 m [1], laid and then buried |
| Market, farm | open ground, pole and thatch sheds **U** |

**1 Classical (500 BC-500 AD): Teotihuacan, Cholula, early Maya**

| Part | Made of |
|---|---|
| House walls | Teotihuacan: stone and adobe compounds, plastered, flat roofs **U**; Maya: bajareque and thatch |
| Temple | talud-tablero: sloping foot, framed upright panel [3]; `me-tezontle` rubble, `me-andesite-basalt` slabs [4]; all under `me-lime-stucco`, often red |
| Floors, plaza | crushed tepetate, clay, then lime plaster [4] |
| Cholula | adobe core, slab frames, now rebuilt **U** |
| Fortification | Maya ditch and earth bank (Becan) [5] |

**2 Medieval (500-1450): Maya Classic, Puuc, Chichen Itza, Toltec**

| Part | Made of |
|---|---|
| House walls, roof | bajareque on a stone footing, palm thatch, round or square ends [6]; highlands adobe. Ceren: adobe corner columns, bajareque panels, grass thatch [7] |
| Palace, temple | lime-rubble core with thin cut facing `me-limestone-maya`; the core carries, so facing can fall and the vault stands [8]. Palenque: modelled stucco; Comalcalco: fired brick under stucco [9] |
| Colour | red first, then yellow, green, blue [9]; Chichen Itza red, green, blue, purple [10] |
| Road | sacbe: Chichen no. 1 is 270 x 9 m [10]; Coba-Yaxuna about 10 m wide, raised 40-45 cm [11]; rubble, sascab, edge stones |
| Fortification | Mayapan: stone wall 9.1 km long [12] |
| Market, harbour | thatch on posts; beach landing, timber **U** |

**3 Renaissance (1450-1750): Aztec first, New Spain in the second half**

| Part | First half | Second half |
|---|---|---|
| House walls | adobe on stone footings, plastered | adobe or rubble, `me-limewash-colonial`, `me-cantera` frames |
| House roof | flat earth and lime on beams in town **U**; thatch in the country | flat roof with spouts in Mexico City and Puebla **U**; `me-barrel-tile` in wet hills and the south |
| Temple | tezontle and basalt core, stuccoed and painted all over [13]; twin stairs | church of tezontle with cantera portal |
| Palace | tezontle, plaster, cedar beams | tezontle with cantera (National Palace, cathedral [14]) |
| Road | stone and earth causeways with bridge gaps **U** | mule road, cobbles |
| Showpiece | `me-maya-blue`, red | `me-talavera-tile` fronts, mainly 1650-1750 [15] |
| Panama | bajareque, palm | Panama Viejo stone with lime; cathedral tower 1626 (one guide) |

**4 Industrial (1750-1900):** same walls, brighter limewash; capital paved with stone about 1789-94 (search digest citing Katzman). Yucatan: French roof tiles came as ballast, patterned cement floor tiles [16]. Panama's old town: lime walls, timber balconies, tile, later iron sheet **U**. Farm: hacienda of rubble and limewash.
**5 Modern (1900-45):** cantera and brick fronts, first concrete; villages still adobe, tile and thatch.
**6 Atomic (1945-80):** Ciudad Universitaria: concrete slabs on `me-pedregal-stone`, volcanic stone as structure and cladding [17]; library tower in stone mosaic (photo P2). Self-built block houses, `me-painted-concrete`.
**7 Information (1980-):** painted block houses, flat slabs with reinforcing bars standing out, roof tanks **U**; `me-tianguis-tarp` markets, mostly white from above with blue, red and pink (photo P3); palapas in resorts.

Bridges, at all dates: rope and timber before 1521, then lime-and-stone arches **U**.

### Weathering
- **Limestone and stucco:** black cyanobacteria film where rain and sun reach; green only in shade and rooms [18]; pink patches too (Chichen Itza) [19]. Put black on cornices, step tops and runs; keep sheltered walls cream and orange.
- **Thatch:** neutral grey in the open, black under trees; renewed every 10-12 years [20]; ridge rots first.
- **Adobe:** hollowed foot, rounded top, pits; plaster falls in ragged patches; joints stand proud or recede.
- **Red stucco:** rubs to pink; paint survives under ledges.
- **Tezontle:** hardly changes; the cantera beside it blackens and flakes.
- **Barrel tile:** dark brown with black and grey lichen, not orange.
- **Limewash:** chalks; older colours show at the foot and under spouts.
- **Green Oaxaca stone:** pale grey to bluish green, stronger when wet [21].

### Typical combinations on one building
1. Maya house: 20-40 cm stone footing, red daub, white limewash band, grey thatch two thirds of total height.
2. Maya palace: plain cream lower wall, three-part cornice, mosaic frieze in deep relief, black film on ledges, red and white paint when new.
3. Teotihuacan body: red or white panel in a projecting frame, white ledges, sloping foot.
4. Aztec temple: white stucco, red and blue shrine bands, serpent heads at the stair foot.
5. Mexico City palace: wine-red tezontle fields, buff-grey cantera frames and quoins, flat roof with finials.
6. Puebla front: red brick and tile, white mouldings, grey stone doors.
7. Small town: ochre body, red dado, grey stone door frame, tile or flat roof, cobbles.

### Commonly drawn wrong
- Grey bare-stone pyramids in living cities. They were plastered and painted; bare stone is the ruin.
- Everything in Maya blue. It is an accent; red and white dominate.
- Round huts with conical straw roofs. The Yucatan house is long, hipped, with rounded ends.
- Wide mortar joints in Puuc facing and squared tezontle. Joints are nearly closed.
- Tezontle as one flat red. Red, wine, brown and charcoal blocks are mixed.
- Morelia stone as bright pink. In sunlight it is cream with a little pink (one overexposed photo).
- Tile roofs on central Mexico City. Roofs there are flat.
- Stone at La Venta. The mound is clay; only columns and monuments are stone.

### Geometry the materials need
- **Thatch:** shaggy silhouette, eave 15-25 cm thick, ridge bundle with crossed poles.
- **Bajareque:** posts visible, lumpy face, open gap under the eaves (poles run on at least 10 cm above the mud at Ceren [7]).
- **Talud-tablero:** panel set back 10-25 cm inside a slab frame; the frame overhangs the slope.
- **Puuc:** relief 10-50 cm; flat colour cannot replace its shadows.
- **Stucco:** rounded arrises, soft undulation; no block pattern showing unless ruined.
- **Tezontle:** open pores 1-8 mm; cantera stands 3-10 cm proud.
- **Barrel tile:** real half-round covers at the eaves, rows out of line, white lime ends.
- **Sacbe:** raised bed with big edge stones.
- **Flat roofs:** parapet and spouts 0.5-0.8 m long.
Sizes without a source were estimated from the photographs.

### Sources
Only Wikipedia articles 9, 10 and 13 were read as text. All others were seen only as search extracts; five hosts tried directly were refused.
[1] en.wikipedia.org/wiki/La_Venta · [2] digitalassets.lib.berkeley.edu/anthpubs/ucb/proof/pdfs/kas025-005.pdf · [3] en.wikipedia.org/wiki/Talud-tablero · [4] ancientengrtech.wisc.edu/teotihuacan/construction/ · [5] cambridge.org "Rehabilitating Becan", doi 10.1017/S0956536121000262 · [6] yucatantoday.com/en/the-traditional-maya-house · [7] muse.jhu.edu/books/9780292798786/9780292798786-12.pdf · [8] en.wikipedia.org/wiki/Puuc · [9] en.wikipedia.org/wiki/Maya_architecture · [10] en.wikipedia.org/wiki/Chichen_Itza · [11] themayanruinswebsite.com/coba-yaxuna-sacbe.html · [12] resolve.cambridge.org, "Fortress Mayapan" · [13] en.wikipedia.org/wiki/Templo_Mayor · [14] en.wikipedia.org/wiki/Tezontle · [15] ebsco.com/research-starters/history/historic-centre-puebla · [16] yucatanliving.com/culture/yucatan-and-france; mexiconewsdaily.com (Merida, architectural secrets) · [17] whc.unesco.org/document/152171 · [18] sedici.unlp.edu.ar/handle/10915/187005 · [19] pmc.ncbi.nlm.nih.gov/articles/PMC4763013 · [20] yucatantoday.com/en/blog/the-mighty-huano; backyardnature.net/yucatan/101/thatch.htm · [21] iugs-geoheritage.org/geoheritage_stones/oaxaca-green-tuff/
Photos on Commons: P1 "La Venta Columnas de basalto.jpg" · P2 "UNAM main library building with base pavilion.jpg" · P3 "Tianguis del Chopo desde el aire 01.jpg"

## Andes, all eras

Source status: Wikipedia pages marked * were read through the API. All other sources were seen only as search extracts. Uncited claims are general knowledge, or read from the photographs where stated; treat them as unverified. Numbers "est." are judged from photographs. Colours, photos and build-up are in `andes.json`. Confidence there rates identity and hue; lightness is an assumed range for most stones.

### What things were made of

| Era | Houses | Palace / civic / temple | Defence, streets, plazas, works |
|---|---|---|---|
| 0, to 500 BC | Coast: adobe, quincha, reed mats. Sierra: fieldstone in mud, ichu roof | Chavin: quartzite, sandstone, white granite, black limestone in courses of changing height [8][9]. Coast: adobe platforms with clay relief | Earth plazas, stone-lined sunken courts, earth paths |
| 1, 500 BC-500 AD | Same. Lake: totora | Moche: mould-made adobe pyramids [3][4], polychrome clay relief in black, red, sky blue, white, yellow [5]. Early Tiwanaku: red sandstone | Adobe enclosure walls, packed earth |
| 2, 500-1450 | Coast: adobe, tapia, quincha. Sierra: pirka and ichu | Tiwanaku: red sandstone plus grey andesite [6][7]. Chimu Chan Chan: adobe under smooth carved clay [10*] | Double adobe walls of about 10 m on stone footings, narrowing upwards [11] |
| 3a, Inca to 1532 | Fieldstone or adobe on a stone base [1*], clay plaster, bands of colour, thick ichu roof | Ashlar for high-status buildings only [1*]: Cusco andesite, Ollantaytambo rhyolite, Machu Picchu granite. Coast: painted adobe (Tambo Colorado bands of white, red, yellow [12]) | Sacsayhuaman limestone; paved roads and stairs where needed, otherwise earth or sand [13*]; grass bridges [14*]; pirka terraces |
| 3b, viceroyalty to 1750 | Adobe on Inca stone or pirka, limewash, barrel tile. Lima: adobe below, quincha above, flat mud roof | Cusco: andesite and brick churches on Inca walls [2*]. Arequipa: white sillar. Lima: stuccoed adobe, brick, quincha | Cobbled streets, often with a central drain; stone arch bridges; adobe city walls |
| 4, 1750-1900 | Same, more colour wash; Lima glazed box balconies | Sillar, stucco, imported iron late | River cobble and setts; calamina arrives late |
| 5, 1900-45 | Adobe persists; brick for the wealthy | Neo-colonial and eclectic stucco, timber balconies revived | Shared concrete and asphalt |
| 6, 1945-80 | Coast: reed-mat huts, then brick. Sierra: adobe with calamina | Shared concrete, glass | Shared |
| 7, 1980- | Hollow brick in concrete frame, flat roof with starter bars; tile kept in historic centres | Shared glass and concrete; sillar and Inca-style facing | Concrete slab streets, asphalt |

Markets: open plazas with cloth or reed awnings until iron halls. Harbours: beaches and totora boats, no stone quays before the Spanish. Farm buildings: pirka or adobe with ichu; Inca storehouses in pirka.

### Regions

- **North coast** (Moche, Chimu): grey-tan adobe, no rain, flat or lightly pitched mat and mud roofs, relief everywhere.
- **South coast** (Inca): adobe with painted bands.
- **Cusco sierra**: dark grey andesite, grey limestone, red-brown adobe, mixed ochre fieldstone.
- **Urubamba**: pale granite, pink rhyolite.
- **Titicaca**: red sandstone, red soil, totora.
- **Arequipa**: white and some pink sillar, often colour-washed.
- **Lima**: painted stucco, dark or painted balconies, grey dust.

### Key sizes

- Huaca del Sol adobes: 8-11 cm high in early stages, 12-18 cm later; wider than high; within 2 cm of each other in one wall segment [4]. Full length not found; 0.34 m is est.
- Later adobe: 0.75 x 0.35 x 0.15 m on a Getty drawing [15]. Inca adobe size UNVERIFIED.
- Raqchi wall: 1.65 m thick at the foot, 1.30 m higher up (travel source).
- Coricancha: blocks est. 0.35-0.8 m long, 0.25-0.45 m high, no mortar [2*]; curved wall about 6 m high.
- Sacsayhuaman: tallest stone 8.2-9 m, 128-200 t by source [16].
- Ollantaytambo monoliths: about 3.8 m high, 1-2 m wide, strips 0.1-0.15 m (weak source).
- Pumapunku: largest slab 7.8 x 5.2 x 1.1 m [7]; H-blocks about 1 m high.
- Gold plates: about 700, half a metre square, 2 kg "reportedly", which computes to 0.4 mm thick.
- Roads: mostly 1-4 m wide; 3-16 m on the northern route [17].
- Q'eswachaka: 28 x 1.2 m [18]; six cables, four below and two as rails.
- Sillar: 40 x 40 x 20 cm; porosity 46.5% white, 35.5% pink [19].
- Quincha: posts 0.75 m apart, mud about 3 cm, double partitions about 0.30 m [15].
- Modern brick: 23 x 12.5 x 9 cm; pandereta 23 x 11 x 9 cm.

### Weathering

- **Adobe**: rain cuts vertical flutes and rounds wall heads into loaves (visible at Huaca del Sol and Chan Chan). Salt eats the foot. Under a roof it stays crisp.
- **Painted relief**: red, yellow and blue vanish from raised parts first; white and mud remain.
- **Andesite**: barely ages. Brown film near joints, rain streaks, hand polish.
- **Limestone**: pits, black streaks, orange stain below overhangs.
- **Granite**: nearly black lichen outdoors, warm and pale where sheltered; moss on wall heads.
- **Red sandstone**: flakes, pale lichen rosettes, red mud splash.
- **Ichu**: gold for about a year, then grey-brown; eaves fray, ridge sinks.
- **Limewash**: stained foot, peels to brown mud.
- **Tile**: black lichen specks, lime lumps on ridges, slipped eave tiles.
- **Sillar**: soft, open pits, beige-grey patina.
- **Lima brick**: dust turns it grey-brown (measured); in the sierra it stays orange.

### Typical combinations

1. Inca house: pirka 0.6-0.9 m thick, clay plaster, trapezoid niches, 50-60 degree ichu roof (pitch est.).
2. Inca temple: three fitted courses, rougher stone or adobe above, plaster, thatch; gold band only at Coricancha.
3. Moche temple: stepped adobe, white slip, registers of red, yellow, blue and black.
4. Chimu court: plain earth-coloured relief, diamond lattice, low benches.
5. Tiwanaku platform: red pillars with smaller infill, grey andesite gateway.
6. Cusco casona: bare Inca wall to 2-4 m, white adobe above, blue or brown timber, tile.
7. Lima house: painted stucco, long box balcony, flat roof.
8. Today: brick side walls, painted plaster only on the street front, calamina or bare slab on top.

### Commonly drawn wrong

- **Bare stone everywhere.** Most Inca buildings were fieldstone and adobe [1*], and were plastered.
- **Empty gables.** The ruins lack their roofs; the city was dominated by steep thick thatch.
- **Beige stone for Cusco.** It is neutral mid-grey (measured 1.00 : 1 : 0.98).
- **Mortar lines in fitted masonry.** The line is a shadow in a groove between rounded edges; the contact itself is a hair.
- **Equal pillowing.** Coricancha is nearly flat; Hatun Rumiyoc and Sacsayhuaman bulge.
- **One Inca stone.** Andesite, limestone, granite and rhyolite belong to different places.
- **Gold buildings.** Only sheet on the main temple.
- **Orange Moche adobe.** Coastal mud is grey-tan; photographs look orange from warm balance.
- **Terracotta tile before the Spanish.** None.
- **Bright flat red roofs in Cusco** are painted modern sheet metal.
- **Arches.** Inca openings are trapezoids with lintels; true arches come with the Spanish.

### Geometry the modeller must supply

- Fitted stone: rounded arrises (8-15 mm fine, 30-50 mm polygonal, 50-120 mm Sacsayhuaman), bosses, batter of 3-5 degrees (est.).
- Sacsayhuaman stones are bigger than any tile of texture: model them singly.
- Adobe: soft 10-15 mm arrises, vertical segment seams, melted heads as separate shapes.
- Relief: two levels 20-50 mm apart (est.); lattice pierced.
- Thatch: cut eave 0.3-0.8 m thick (est.), 0.5-0.8 m overhang, rolled ridge.
- Tile: barrel profile at eave and ridge, slight sag.
- Balconies: 0.8-1.2 m deep box with corbels.
- Calamina: use the shared corrugated iron; here unpainted, rust-streaked, weighed down with stones, or painted brick red. Not entered as a separate material.

### Gaps

Tapia has no photograph and no sourced size. Chavin has only a distant view. Pink sillar, fresh orange brick, old sunlit ichu and the yellow plaster have assumed colours. Rhyolite, brick and the rope bridge rest on one photograph each. Gold has none, as no cladding survives.

### Sources

[1*] https://en.wikipedia.org/wiki/Inca_architecture
[2*] https://en.wikipedia.org/wiki/Coricancha
[3] https://en.wikipedia.org/wiki/Huaca_del_Sol
[4] https://www.latinamericanstudies.org/moche/moche-huaca.pdf and https://journals.maine.edu/andean_past/article/download/2825/2818/2820
[5] https://en.wikipedia.org/wiki/Huaca_de_la_Luna
[6] https://en.wikipedia.org/wiki/Tiwanaku
[7] https://en.wikipedia.org/wiki/Pumapunku
[8] https://en.wikipedia.org/wiki/Chav%C3%ADn_de_Huantar
[9] https://en.wikipedia.org/wiki/Chav%C3%ADn_culture
[10*] https://en.wikipedia.org/wiki/Chan_Chan
[11] https://www.worldhistory.org/trans/es/1-13245/chan-chan/
[12] https://artsandculture.google.com/story/_gUhqXjypwLoLw
[13*] https://en.wikipedia.org/wiki/Inca_road_system
[14*] https://en.wikipedia.org/wiki/Inca_rope_bridge
[15] https://www.getty.edu/conservation/publications_resources/pdf_publications/pdf/proyecto_v2_apen_c_ca.pdf
[16] https://www.worldhistory.org/Sacsayhuaman/
[17] https://www.worldhistory.org/article/757/the-inca-road-system/
[18] https://structurae.net/en/structures/queshuachaca
[19] https://www.mdpi.com/2076-3417/11/22/10571/htm

## Oceania, all eras

Facts without a link, and sizes marked "est.", come from general knowledge or the photographs and are UNVERIFIED. Links seen only as search excerpts are marked (x): those sites were not opened. Material ids refer to `oceania.json`.

### What was built, by era
Settlement: Samoa and Tonga from about 800 BC; the Societies and Marquesas about 1000 AD; Hawaii, Rapa Nui and Aotearoa after that (UNVERIFIED dates). In eras 0-1 draw only the Samoa/Tonga set.

| Part | 0-1 Ancient, Classical | 2-3 Medieval, Renaissance | 4 Industrial | 5 Modern | 6-7 Atomic, Information |
|---|---|---|---|---|---|
| House walls | none: posts and let-down plaited blinds [1] | same; Hawaii: pili grass over the whole frame [2]; Maori: raupo bundles, reeds, tree-fern slabs [3x] | + weatherboard, coral-lime houses | weatherboard | open concrete posts, fibre-cement, block |
| House roof | sugarcane leaf, or coconut [1] | + pandanus (Tahiti, Cooks [4x]), pili, raupo/toetoe | thatch; corrugated iron in towns | painted iron replaces thatch | painted iron; thatch for beach fale |
| Trim, doors | sennit-lashed timber [1] | carved, red-ochred timber in Aotearoa [5][6x] | sash windows, fretwork | same | aluminium, painted concrete |
| Palace, civic | large guest house on a high platform | Nan Madol basalt logs, from 1180 AD [7]; fale tele; wharenui | `Iolani Palace: brick faced with concrete, 1882 [8]; Government Buildings, Wellington: kauri imitating stone, 1876 [9x] | timber and concrete halls | fale-shaped halls; Te Papa: precast concrete [10x] |
| Temple | stone or earth mound | marae, ahu, heiau: dry stone, coral slabs [11][12]; Tongan langi [13x] | mission churches: coral-lime plaster; Kawaiaha`o: coral blocks [14x] | rendered twin-tower churches | concrete churches |
| Fortification | ditch and bank | Maori pa: palisades, ditches [15x] | musket pa, flax-padded palisade [15x] | concrete coast batteries | none |
| Street, plaza, road | grass and sand green (malae), coral paths | same; paved marae courts | crushed coral, mud, gravel | coral road, asphalt in towns | asphalt |
| Bridge | logs, stepping stones | same | timber trestle | timber, steel | concrete |
| Harbour | beach, canoe shed | dry-stone quays and seawalls | timber wharf | timber and concrete wharf | concrete |
| Market, farm | open shed | same; raised carved storehouse (pataka) | iron-roofed shed | iron shed | open concrete hall, painted iron |

**Regional keys**
- Samoa/Tonga: oval open house on a black stone plinth; sugarcane roof.
- Tahiti/Marquesas: pandanus roof on basalt paepae. Elite platforms used very large facade stones and cut red tuff [16x].
- Hawaii: thatch to the ground; black lava walls; white coral sand.
- Rapa Nui: brown tuff statues and red scoria topknots on grey basalt platforms.
- Aotearoa: low gabled house with a deep porch, red carvings, palisades. No coral at all.
- Pohnpei: the only place for columnar basalt. Nandauwas walls are 5.5-7.5 m high [7].

### Weathering
- **Thatch** turns from straw-gold to neutral grey-brown. In photographs it is only 1.17 times redder than green. Good sugarcane thatch lasts about seven years [1]; pili is renewed every 4-5 years [2x]. Ridges fail first.
- **Basalt** gets a brown skin, pale lichen on upper faces, and moss where wet. Young Hawaiian lava stays black.
- **Coral stone** goes from cream to mid grey-brown. Kawaiaha`o's wall measures a quarter of the brightness of its white columns.
- **Limewashed or rendered churches** blacken with algae on ledges, tower tops and below cornices (Safotu).
- **Tuff** loses its surface quickly and grows white lichen; the statues were first rubbed smooth with pumice [11m].
- **Painted iron** chalks, each sheet differently; rust starts at laps and nails.
- **Posts** go silver grey with long cracks; the foot rots.

### Typical combinations
1. Samoa, eras 0-5: lava-stone plinth 0.5-1 m, pebble floor, grey posts, sugarcane dome, plaited-frond ridge, rolled blinds under the eave.
2. Samoa, eras 6-7: the same plan with concrete steps, posts painted green, green or blue iron roof, white fascia, still with plaited blinds (Lelepa photo).
3. Hale on a platform: pili skin, grey paling fence, black rubble, white sand (Honaunau photo).
4. Wharenui, traditional: raupo walls, reed-lined porch, red carvings, painted rafters. From the later 19th century: iron roof, cream boards, gloss-red carvings.
5. Mission village: white coral-lime church with red roof among thatched houses.
6. New Zealand town: white or stone-cream weatherboard, red or green iron, darker trim.

### Commonly drawn wrong
- Yellow "tiki bar" thatch everywhere. New roofs only are gold.
- Solid walls on Samoan houses.
- Coral churches in snow-white blocks: block walls are grey-brown; only plaster and columns are white.
- Bright red topknots: the one at Tahai is brown with red only in chips.
- Moai in grey granite: they are yellow-brown tuff. More than 900 are known, all but 53 of tuff [11m].
- Bright uniform red on early Maori carving: that is modern paint.
- Nan Madol as vertical columns: the logs lie flat, in layers of long sides and polygonal ends.
- The Ha`amonga lintel resting on top like Stonehenge: it sits in slots, tops level [17].
- Paved stone streets.

### Geometry the modeller needs
- **Thatch:** eave lip 0.15-0.25 m (est.); courses advance 0.076 m [1]; pandanus rows about 0.05 m, rafters 0.48 m apart [4x]; plaited ridge cap; rounded fale ends with real curvature.
- **Samoan posts:** outer 7.6-10 cm thick, 0.9-1.2 m apart, 1.5 m high; centre posts 15-30 cm [1].
- **Blinds:** mats 0.3 x 0.9 m [1]; mostly shown rolled up.
- **Columnar basalt:** logs up to about 5-6 m [7x]; model individually on hero walls, with rising corners.
- **Heiau:** Pu`ukohola walls 4.9-6.1 m high; 3-3.7 m thick at the base, 1.5-1.8 m at the top [12x]. Dry, with chinking stones.
- **Vinapu:** slabs averaging 2.5 x 1.7 m, tight joints [18x].
- **Ha`amonga:** 5.2 m high, 5.8 m long, 1.4 m wide; three stones [17].
- **Kawaiaha`o:** walls 0.84 m thick, almost 14,000 stones of 90-540 kg [14x]. Another survey gives 0.69 m at the gallery and 1.12 m in the basement.
- **Palisade:** heavy posts 0.25-0.46 m, others 0.2-0.3 m; about 3 m high, sometimes over 6 m [15x].
- **Corrugated iron:** pitch 76.2 mm, depth 17-19 mm, cover 762 mm [19x]. Modern data; the early profile was deeper and rounder.
- **Wharenui:** bargeboards, gable mask, side posts, sill and porch depth are models, not texture.

### Sources
1 https://en.wikipedia.org/wiki/Architecture_of_Samoa
2 https://en.wikipedia.org/wiki/Hale_(architecture) (x) and https://www.mauimagazine.net/?p=55018 (x)
3 https://teara.govt.nz/en/maori-housing-te-noho-whare/print
4 https://nzetc.victoria.ac.nz/tm/scholarly/tei-BucMate-t1-body-d1-d5-d3.html (chapter; exact page within it not confirmed)
5 https://en.wikipedia.org/wiki/Wharenui
6 https://www.theprow.org.nz/maori/kokowai/
7 https://en.wikipedia.org/wiki/Nan_Madol ; log sizes https://smarthistory.org/?p=31902 and https://wol.jw.org/en/wol/d/r1/lp-e/102001006
8 https://en.wikipedia.org/wiki/%CA%BBIolani_Palace
9 https://nzhistory.govt.nz/media/photo/government-buildings-wellington
10 https://www.tepapa.govt.nz/node/584
11 https://en.wikipedia.org/wiki/Marae ; 11m https://en.wikipedia.org/wiki/Moai
12 https://en.wikipedia.org/wiki/Heiau ; https://www.nps.gov/parkhistory/online_books/kona/history7b.htm (one of several pages of this book; page not confirmed)
13 https://www.cambridge.org/core/product/61E5AB1BFFA00935DBD17112CB90AAE5
14 https://sah-archipedia.org/buildings/HI-01-OA58 ; https://chinesedrywall.wje.com/projects/detail/kawaiahao-church
15 https://nzetc.victoria.ac.nz/tm/scholarly/tei-BesPaMa-t1-body-d3-d1-d5.html
16 https://whc.unesco.org/document/208483 ; https://scholarspace.manoa.hawaii.edu/items/32c3b9f2-05fa-44a4-8d15-716913b32c67
17 https://en.wikipedia.org/wiki/Ha%CA%BBamonga_%CA%BBa_Maui (x)
18 https://www.pbs.org/wgbh/nova/easter/explore/ahuvinapu.html
19 https://www.eboss.co.nz/assets/literature/33946/RI-CC000C-PROFILE-SUMMARY-CORRUGATE.pdf

## Reference photographs

All on Wikimedia Commons; none is in the repository. `research/commons.py measure` read the colours.

| File | Author | Licence | For | Shows |
|---|---|---|---|---|
| [JiayuguanWall.jpg](https://commons.wikimedia.org/wiki/File:JiayuguanWall.jpg) | User:Doron | CC BY-SA 3.0 | ea-rammed-earth | layered earth wall by Jiayuguan (Ming date, same craft) |
| [Han Dynasty Granary west of Dunhuang.jpg](https://commons.wikimedia.org/wiki/File:Han_Dynasty_Granary_west_of_Dunhuang.jpg) | John Hill | CC BY-SA 3.0 | ea-rammed-earth | Han earth granary ruin; strongly graded picture, used for erosion shape and not for colour |
| [Hahoe Folk Village - panoramio.jpg](https://commons.wikimedia.org/wiki/File:Hahoe_Folk_Village_-_panoramio.jpg) | Raki_Man | CC BY 3.0 | ea-earth-plaster, ea-packed-earth-street, ea-thatch-straw, ea-tile-grey-early | mud wall under a straw eave |
| [Korea-Samcheok-Gulpijip-Bark shingled house-01.jpg](https://commons.wikimedia.org/wiki/File:Korea-Samcheok-Gulpijip-Bark_shingled_house-01.jpg) | by Junho Jung at Flickr from South Korea | CC BY-SA 3.0 | ea-bark-roof, ea-earth-plaster, ea-packed-earth-street, ea-stone-base, ea-timber-bare | ochre clay plinth, bright exposure |
| [YoshinogariDwellings.jpg](https://commons.wikimedia.org/wiki/File:YoshinogariDwellings.jpg) | No machine-readable author provided. Fg2 assumed (based on c | Public domain | ea-packed-earth-street, ea-thatch-miscanthus, ea-wattle-daub | raw clay kerb of a reconstructed pit house, in eave shade |
| [Yoshinogari1.jpg](https://commons.wikimedia.org/wiki/File:Yoshinogari1.jpg) | Flamebroil at English Wikipedia | CC BY-SA 3.0 | ea-packed-earth-street, ea-thatch-miscanthus, ea-timber-bare | raised granary roof |
| [Naiku 04.jpg](https://commons.wikimedia.org/wiki/File:Naiku_04.jpg) | N yotarou | CC BY-SA 4.0 | ea-thatch-miscanthus, ea-timber-bare, ea-timber-hinoki-new | sunlit shrine roof at Ise |
| [Itsukushima Gate.jpg](https://commons.wikimedia.org/wiki/File:Itsukushima_Gate.jpg) | JordyMeow | CC BY-SA 3.0 | ea-timber-vermilion | gate leg, lit strip |
| [Horyu-ji08s3200.jpg](https://commons.wikimedia.org/wiki/File:Horyu-ji08s3200.jpg) | 663highland | CC BY 2.5 | ea-stone-base, ea-tile-grey-early | Horyu-ji lower roof, too deep in shade to use for colour |
| [Gao Yi Que2.jpg](https://commons.wikimedia.org/wiki/File:Gao_Yi_Que2.jpg) | Zeus1234 | CC BY-SA 3.0 | ea-stone-base, ea-tile-grey-early | Han stone gate tower that copies a tiled roof: round tile ends, wide spacing, straight slope (shape only) |
| [Bricks from tomb doorways. Clay. Han Dynasty, 206 BC to 220 CE. From C](https://commons.wikimedia.org/wiki/File:Bricks_from_tomb_doorways._Clay._Han_Dynasty,_206_BC_to_220_CE._From_China._Victoria_and_Albert_Museum,_London.jpg) | Osama Shukir Muhammed Amin FRCP(Glasg) | CC BY-SA 4.0 | ea-brick-grey | Han stamped brick, lit jamb; plinth below reads #b0c1d3 |
| [Han Tomb at Lei Cheng Uk.jpg](https://commons.wikimedia.org/wiki/File:Han_Tomb_at_Lei_Cheng_Uk.jpg) | scotted400 | CC BY-SA 3.0 | ea-brick-grey | earth-stained vault bricks, mixed light |
| [Eastern Han tomb, Luoyang 2.jpg](https://commons.wikimedia.org/wiki/File:Eastern_Han_tomb,_Luoyang_2.jpg) | Gary Lee Todd | CC BY-SA 4.0 | ea-brick-grey | bond and joints; lamp light, not for colour |
| [ToyokuniJinja-BarkRoof-M1733.jpg](https://commons.wikimedia.org/wiki/File:ToyokuniJinja-BarkRoof-M1733.jpg) | No machine-readable author provided. Fg2 assumed (based on c | Public domain | ea-bark-roof | cut bark edge, gable |
| [Fukiya katayama house01s3200.jpg](https://commons.wikimedia.org/wiki/File:Fukiya_katayama_house01s3200.jpg) | 663highland | CC BY 2.5 | ea-bamboo | smoked bamboo pole indoors in lamp light; shows only how dark it can go |
| [Himeji Castle No09 055.jpg](https://commons.wikimedia.org/wiki/File:Himeji_Castle_No09_055.jpg) | Corpse Reviver | CC BY 3.0 | ea-tile-grey | Himeji gate eaves: round and pan end tiles in close-up |
| [Roof architecture in Pingyao.JPG](https://commons.wikimedia.org/wiki/File:Roof_architecture_in_Pingyao.JPG) | IceUnshattered | CC BY-SA 4.0 | ea-brick-grey-ming, ea-tile-grey | Pingyao barrel tiles, ridge and brick in hard light |
| [OsakaCastleOtemonGate.jpg](https://commons.wikimedia.org/wiki/File:OsakaCastleOtemonGate.jpg) | Markus Leupold-Löwenthal | CC BY-SA 3.0 | ea-granite, ea-iron-clad-gate, ea-lacquer-black, ea-plaster-white, ea-tile-grey | Osaka Otemon roof and lit shikkui together |
| [S%C3%A9oul palais.jpg](https://commons.wikimedia.org/wiki/File:S%C3%A9oul_palais.jpg) | daplaza@free.fr | CC BY 3.0 | ea-dancheong-korea, ea-lacquer-vermilion, ea-tile-grey | Korean eaves edge and corner ornaments |
| [Front view of the Imperial Throne Hall Geunjeongjeon at Gyeongbokgung ](https://commons.wikimedia.org/wiki/File:Front_view_of_the_Imperial_Throne_Hall_Geunjeongjeon_at_Gyeongbokgung_Palace_with_blue_sky_in_Seoul.jpg) | Basile Morin | CC BY-SA 4.0 | ea-granite-korea, ea-tile-grey | Geunjeongjeon roof at a distance |
| [Palace of Earthly Tranquility (20220218133044).jpg](https://commons.wikimedia.org/wiki/File:Palace_of_Earthly_Tranquility_(20220218133044).jpg) | N509FZ | CC BY-SA 4.0 | ea-brick-grey-ming, ea-lacquer-vermilion, ea-paving-brick, ea-tile-glazed-green, ea-tile-glazed-yellow, ea-wall-palace-red | Palace of Earthly Tranquility, winter light |
| [Gate of Supreme Harmony 20160826-4.jpg](https://commons.wikimedia.org/wiki/File:Gate_of_Supreme_Harmony_20160826-4.jpg) | そらみみ | CC BY-SA 4.0 | ea-bronze, ea-paving-brick, ea-paving-slab, ea-tile-glazed-yellow | Gate of Supreme Harmony, full sun |
| [Flickr - archer10 (Dennis) - China-6164.jpg](https://commons.wikimedia.org/wiki/File:Flickr_-_archer10_(Dennis)_-_China-6164.jpg) | Dennis G. Jarvis | CC BY-SA 2.0 | ea-dancheong-caihua, ea-marble-white, ea-tile-glazed-yellow, ea-wall-palace-red | roofs, lit and raking |
| [Neun-Drachen-Mauer.jpg](https://commons.wikimedia.org/wiki/File:Neun-Drachen-Mauer.jpg) | Seebeer | Public domain | ea-marble-white, ea-tile-glazed-blue, ea-tile-glazed-green | Nine Dragon Wall, green waves and frieze |
| [Gubeikou Gate.jpg](https://commons.wikimedia.org/wiki/File:Gubeikou_Gate.jpg) | Sgnpkd | CC BY-SA 4.0 | ea-brick-grey-ming | rebuilt gate at Gubeikou: brick coursing with pale joints |
| [20090529 Great Wall 8185.jpg](https://commons.wikimedia.org/wiki/File:20090529_Great_Wall_8185.jpg) | Jakub Hałun | CC BY-SA 3.0 | ea-brick-grey-ming | Great Wall near Jinshanling: old faces, partly ochre |
| [Palace color decorative painting.JPG](https://commons.wikimedia.org/wiki/File:Palace_color_decorative_painting.JPG) | Gisling | CC BY-SA 4.0 | ea-dancheong-caihua, ea-lacquer-vermilion | gate columns with strong gloss |
| [Kinkaku-ji in November 2016 -02.jpg](https://commons.wikimedia.org/wiki/File:Kinkaku-ji_in_November_2016_-02.jpg) | Martin Falbisoner | CC BY-SA 4.0 | ea-gold-leaf, ea-shingle-bark | Golden Pavilion in sun |
| [Flickr - archer10 (Dennis) - China-6237.jpg](https://commons.wikimedia.org/wiki/File:Flickr_-_archer10_(Dennis)_-_China-6237.jpg) | Dennis G. Jarvis | CC BY-SA 2.0 | ea-bronze, ea-gold-leaf, ea-lattice-paper, ea-paving-brick | gilded bronze lion, strongly processed photo |
| [Himeji Castle No09 018.jpg](https://commons.wikimedia.org/wiki/File:Himeji_Castle_No09_018.jpg) | Corpse Reviver | CC BY 3.0 | ea-plaster-white | Himeji wall inside, even shade, cracks and foot stains |
| [Yixian Hongcun 2016.09.09 17-27-03.jpg](https://commons.wikimedia.org/wiki/File:Yixian_Hongcun_2016.09.09_17-27-03.jpg) | Zhangzhugang | CC BY-SA 4.0 | ea-plaster-white | Hongcun, wash over brick, peeling |
| [Namako-kabe (4003049613).jpg](https://commons.wikimedia.org/wiki/File:Namako-kabe_(4003049613).jpg) | emi moriya from Tokyo, Japan | CC BY-SA 2.0 | ea-lattice-paper, ea-namako-wall | close view, diagonal grid, Izu |
| [Namakokabe -01.jpg](https://commons.wikimedia.org/wiki/File:Namakokabe_-01.jpg) | Aimaimyi | CC BY-SA 3.0 | ea-namako-wall | whole gable, old tiles, late 19th c. type |
| [HimejiCastleAccess.JPG](https://commons.wikimedia.org/wiki/File:HimejiCastleAccess.JPG) | Sergio Perez | CC BY 2.5 | ea-granite | Himeji: rough walls with pinning stones |
| [%EA%B2%BD%EB%B3%B5%EA%B6%81 %ED%9D%A5%EB%A1%80%EB%AC%B8 %EC%98%81%EC%A](https://commons.wikimedia.org/wiki/File:%EA%B2%BD%EB%B3%B5%EA%B6%81_%ED%9D%A5%EB%A1%80%EB%AC%B8_%EC%98%81%EC%A0%9C%EA%B5%90_%EC%A0%84%EA%B2%BD(%EA%B6%81%EB%8A%A5%EC%9C%A0%EC%A0%81%EB%B3%B8%EB%B6%80)-min.jpg) | Royal Palaces and Tombs Center | KOGL Type 1 | ea-granite-korea | Yeongjegyo bridge, Gyeongbokgung: deck, paving, parapet walls |
| [Lhasa, Potala 1999 05.jpg](https://commons.wikimedia.org/wiki/File:Lhasa,_Potala_1999_05.jpg) | LBM1948 | CC BY-SA 4.0 | ea-tibetan-wall | Potala south face: stairs, battered walls, friezes |
| [Narrow lanes in the city - Mohenjo-daro.jpg](https://commons.wikimedia.org/wiki/File:Narrow_lanes_in_the_city_-_Mohenjo-daro.jpg) | Soban | CC BY-SA 3.0 | sa-brick-harappan, sa-earth-alluvium | Mohenjo-daro lane; fired-brick walls, English-type bond, under a mud-slurry conservation coat / shaded wall |
| [Towards houses - Mohenjo-daro .jpg](https://commons.wikimedia.org/wiki/File:Towards_houses_-_Mohenjo-daro_.jpg) | Quratulain | CC BY-SA 3.0 | sa-brick-harappan, sa-earth-alluvium | Mohenjo-daro: eroded brick walls, brick-on-edge course, drain or lane, white salt / crumbled brick |
| [Mud brick houses.jpg](https://commons.wikimedia.org/wiki/File:Mud_brick_houses.jpg) | Verity Cridland | CC BY 2.0 | sa-mudbrick | Mud-brick houses, place not stated / sunlit wall, near clipping |
| [Traditional Bunong house 2.jpg](https://commons.wikimedia.org/wiki/File:Traditional_Bunong_house_2.jpg) | Pygathrix nigripes | CC BY-SA 4.0 | sa-earth-alluvium, sa-mudbrick, sa-thatch | Bunong house (Cambodia), grass thatch, flattened bamboo walls / bare earth, hue only |
| [Impressions from a Santhal village in the Dinajpur district, Banglades](https://commons.wikimedia.org/wiki/File:Impressions_from_a_Santhal_village_in_the_Dinajpur_district,_Bangladesh_03.jpg) | Kritzolina | CC BY-SA 4.0 | sa-mud-plaster, sa-mud-plaster-ochre | Santhal house wall, Dinajpur: smooth clay coat, red dado, white clay painting / grey-buff clay coat |
| [Chana chapara ghara thatched houese.JPG](https://commons.wikimedia.org/wiki/File:Chana_chapara_ghara_thatched_houese.JPG) | ସୁଭ ପା/Subhashish Panigrahi | CC BY 3.0 | sa-mud-plaster-earth-red | Mud-walled house with half-height verandah wall, Odisha / verandah wall, open shade |
| [Warli art on a house wall at Sanjay Gandhi National Park.jpg](https://commons.wikimedia.org/wiki/File:Warli_art_on_a_house_wall_at_Sanjay_Gandhi_National_Park.jpg) | Blackstardust | CC BY-SA 4.0 | sa-mud-plaster-earth-red | Warli-painted wall, Sanjay Gandhi National Park, Mumbai / red-brown Warli wall, deep shade, hue only |
| [Pawid panels (nipa palm leaf thatching) from the Philippines 04.jpg](https://commons.wikimedia.org/wiki/File:Pawid_panels_(nipa_palm_leaf_thatching)_from_the_Philippines_04.jpg) | Obsidian Soul | CC0 | sa-palm-thatch | New nipa shingles in a stack, glossy under sky light / dark leaves with sky gloss |
| [Amakan (woven split bamboo panels) from the Philippines 01.jpg](https://commons.wikimedia.org/wiki/File:Amakan_(woven_split_bamboo_panels)_from_the_Philippines_01.jpg) | Obsidian Soul | CC0 | sa-bamboo-mat | Room walled with amakan in large twill pattern, split-bamboo floor / back wall, backlit in places |
| [Karla caves Chaitya.jpg](https://commons.wikimedia.org/wiki/File:Karla_caves_Chaitya.jpg) | Kevin Standage (kevinstandage1@googlemail.com) INDIAN TRAVEL | CC BY-SA 2.0 | sa-basalt-cave, sa-timber-teak | Karla great chaitya, interior / wooden rib, dusty |
| [Bagaya Monastery (Innwa).jpg](https://commons.wikimedia.org/wiki/File:Bagaya_Monastery_(Innwa).jpg) | Mayor mt | CC BY-SA 4.0 | sa-timber-teak | Bagaya teak monastery, Inwa / blackened teak wall, backlit |
| [Kanchi-Kudil-1.JPG](https://commons.wikimedia.org/wiki/File:Kanchi-Kudil-1.JPG) | Destination8infinity | CC BY-SA 3.0 | sa-timber-teak | Kanchipuram house, verandah posts / oiled or painted post, species unknown |
| [Ashoka pillar at Vaishali, Bihar, India.jpg](https://commons.wikimedia.org/wiki/File:Ashoka_pillar_at_Vaishali,_Bihar,_India.jpg) | Bpilgrim (talk · contribs) | CC BY-SA 2.5 | sa-sandstone-chunar | Ashokan pillar, Vaishali / shaft, upper |
| [Great Sanchi Stup masonry work.jpg](https://commons.wikimedia.org/wiki/File:Great_Sanchi_Stup_masonry_work.jpg) | Suyash Dwivedi | CC BY-SA 4.0 | sa-sandstone-chunar, sa-sandstone-sanchi | Sanchi Stupa 1, dome masonry / pale buff block at SANCHI, for comparison |
| [Ruwanwelisaya.jpg](https://commons.wikimedia.org/wiki/File:Ruwanwelisaya.jpg) | Lankapic | CC BY 2.5 | sa-paving-stone, sa-stupa-limewash | Ruwanwelisaya, Anuradhapura, modern white coat / fresh white dome |
| [Dharmarajika Stupa.JPG](https://commons.wikimedia.org/wiki/File:Dharmarajika_Stupa.JPG) | Jonas Maria E. at English Wikipedia | Public domain | sa-brick-stupa | Brick stupa base and votive stupas at Sarnath (not Taxila) / votive stupa drum |
| [Dharmarajika stupa,Taxila.jpg](https://commons.wikimedia.org/wiki/File:Dharmarajika_stupa,Taxila.jpg) | Sasha Isachenko | CC BY-SA 3.0 | sa-masonry-gandhara | Dharmarajika, Taxila / block plinth of a votive stupa |
| [Khoai at Shantiniketan in Birbhum district 04.jpg](https://commons.wikimedia.org/wiki/File:Khoai_at_Shantiniketan_in_Birbhum_district_04.jpg) | Pinakpani | CC BY-SA 4.0 | sa-earth-laterite | Eroded laterite at Khoai, Santiniketan / gravelly slope |
| [Dholavira East Gate.jpg](https://commons.wikimedia.org/wiki/File:Dholavira_East_Gate.jpg) | Nizil Shah | CC BY-SA 4.0 | sa-masonry-dholavira | Dholavira, east gate / right wall |
| [Da ong Laterite.JPG](https://commons.wikimedia.org/wiki/File:Da_ong_Laterite.JPG) | Phó Nháy | Public domain | sa-laterite | cut laterite blocks close up (Vietnam): ochre tubes in red clay, open joints |
| [A typical compound for Konkan Homes using Laterite ( Jambha ) Stones -](https://commons.wikimedia.org/wiki/File:A_typical_compound_for_Konkan_Homes_using_Laterite_(_Jambha_)_Stones_-_panoramio.jpg) | Deepak Patil | CC BY-SA 3.0 | sa-laterite | Konkan laterite field-stone wall, sunlit and new face |
| [Moat walls of sandstone - Angkor Wat (6202442648).jpg](https://commons.wikimedia.org/wiki/File:Moat_walls_of_sandstone_-_Angkor_Wat_(6202442648).jpg) | Jorge Láscar from Australia | CC BY 2.0 | sa-laterite | new laterite steps at the Angkor Wat moat (file title says sandstone; the pitted red blocks look like laterite |
| [Int%C3%A9rieur du temple (Preah Khan, Angkor) (6800765996).jpg](https://commons.wikimedia.org/wiki/File:Int%C3%A9rieur_du_temple_(Preah_Khan,_Angkor)_(6800765996).jpg) | Jean-Pierre Dalbéra from Paris, France | CC BY 2.0 | sa-paving-stone-slab, sa-sandstone-angkor, sa-sandstone-banteay-srei | Preah Khan: pale lichened stone in sun |
| [20191210 Angkor Wat outer gallery wall corner-1.jpg](https://commons.wikimedia.org/wiki/File:20191210_Angkor_Wat_outer_gallery_wall_corner-1.jpg) | Balon Greyjoy | Public domain | sa-sandstone-angkor | Angkor Wat: upper gallery wall |
| [Banteaysreimandapa.JPG](https://commons.wikimedia.org/wiki/File:Banteaysreimandapa.JPG) | No machine-readable author provided. Markalexander100 assume | CC BY-SA 3.0 | sa-sandstone-banteay-srei | Mandapa of Banteay Srei, sunlit wall pier |
| [Relief Di Candi Borobudur.jpg](https://commons.wikimedia.org/wiki/File:Relief_Di_Candi_Borobudur.jpg) | Galeri ega | CC BY-SA 4.0 | sa-andesite-java | Borobudur relief wall: rough grey block |
| [Fathepur sikri - wall works.JPG](https://commons.wikimedia.org/wiki/File:Fathepur_sikri_-_wall_works.JPG) | Krishnakumar120283 | CC BY-SA 3.0 | sa-sandstone-red | Fatehpur Sikri carved zigzag panel, even light |
| [Wall, Fatehpur Sikri Fort.jpg](https://commons.wikimedia.org/wiki/File:Wall,_Fatehpur_Sikri_Fort.jpg) | Wikirapra | CC BY-SA 3.0 | sa-paving-stone-slab, sa-sandstone-red | Fatehpur Sikri courtyard wall, red lower part |
| [City wall Fatehpur Sikri.jpg](https://commons.wikimedia.org/wiki/File:City_wall_Fatehpur_Sikri.jpg) | Rashid Jorvee | CC BY-SA 4.0 | sa-sandstone-red | Fatehpur Sikri outer wall, distant |
| [Sculpture of Kandariya Mahadev temple.jpg](https://commons.wikimedia.org/wiki/File:Sculpture_of_Kandariya_Mahadev_temple.jpg) | Joygopal008 | CC BY-SA 4.0 | sa-sandstone-buff | Khajuraho panel background |
| [Khajuraho-12-Kandaria Mahadev-Skulpturenwand-1976-gje.jpg](https://commons.wikimedia.org/wiki/File:Khajuraho-12-Kandaria_Mahadev-Skulpturenwand-1976-gje.jpg) | Gerd Eichmann | CC BY-SA 4.0 | sa-sandstone-buff | sculpture wall in 1976, before or between cleanings |
| [Jaisalmer, India, Jaisalmer Fort, Haveli art.jpg](https://commons.wikimedia.org/wiki/File:Jaisalmer,_India,_Jaisalmer_Fort,_Haveli_art.jpg) | Vyacheslav Argenberg | CC BY 4.0 | sa-sandstone-jaisalmer | haveli wall, plain panel in sun |
| [Jaisalmer Fort Palace Museum-6-Barbicane walls-20131010.jpg](https://commons.wikimedia.org/wiki/File:Jaisalmer_Fort_Palace_Museum-6-Barbicane_walls-20131010.jpg) | Daniel VILLAFRUELA | CC BY-SA 3.0 | sa-sandstone-jaisalmer | bastions of the fort, shaded side (hue only) |
| [1010 CE Brihadishwara Shiva Temple, wall relief, built by Rajaraja I, ](https://commons.wikimedia.org/wiki/File:1010_CE_Brihadishwara_Shiva_Temple,_wall_relief,_built_by_Rajaraja_I,_Thanjavur_Tamil_Nadu_India.jpg) | Richard Mortel from Riyadh, Saudi Arabia | CC BY 2.0 | sa-granite-dravida | Thanjavur relief block |
| [Relief detail, Brihadeeswara.jpg](https://commons.wikimedia.org/wiki/File:Relief_detail,_Brihadeeswara.jpg) | Nittavinoda | CC BY-SA 4.0 | sa-granite-dravida | Thanjavur stair parapet, warm sun |
| [Hazara Rama carving detail.jpg](https://commons.wikimedia.org/wiki/File:Hazara_Rama_carving_detail.jpg) | Zoetrope2012 | CC BY-SA 3.0 | sa-granite-dravida | Hazara Rama temple, Hampi, plinth |
| [Konark Sun Temple - Great Wheel of Konark.jpg](https://commons.wikimedia.org/wiki/File:Konark_Sun_Temple_-_Great_Wheel_of_Konark.jpg) | Bikashrd | CC BY-SA 4.0 | sa-khondalite-odisha | Konark wheel, panels at right |
| [TajMahalDetail20080211-8.jpg](https://commons.wikimedia.org/wiki/File:TajMahalDetail20080211-8.jpg) | Hans A. Rosbach | CC BY-SA 3.0 | sa-marble-makrana | Taj Mahal shaft base, sunlit marble |
| [Semi-Precious Stones Inlay at the Taj Mahal.jpg](https://commons.wikimedia.org/wiki/File:Semi-Precious_Stones_Inlay_at_the_Taj_Mahal.jpg) | Raya Sharbain | CC BY-SA 4.0 | sa-marble-makrana | Taj Mahal dado with flower inlay |
| [Udaipur, India, Architecture of the Udaipur City Palace.jpg](https://commons.wikimedia.org/wiki/File:Udaipur,_India,_Architecture_of_the_Udaipur_City_Palace.jpg) | Vyacheslav Argenberg | CC BY 4.0 | sa-chunam | City Palace court, white wing in sun |
| [Mor chowk wall, City Palace, Udaipur.jpg](https://commons.wikimedia.org/wiki/File:Mor_chowk_wall,_City_Palace,_Udaipur.jpg) | Pablo Nicolás Taibi Cicaré | CC BY 2.0 | sa-chunam | City Palace, Mor Chowk, wall in shade (near neutral) |
| [Bahauddin Zakariya Tomb 01.jpg](https://commons.wikimedia.org/wiki/File:Bahauddin_Zakariya_Tomb_01.jpg) | Wasif Malik | CC BY 2.0 | sa-brick-lakhauri, sa-chunam, sa-tile-multan-blue | lime-white dome, Multan |
| [Ayutthaya Wat Mahatat.jpg](https://commons.wikimedia.org/wiki/File:Ayutthaya_Wat_Mahatat.jpg) | Ahoerstemeier | CC BY-SA 3.0 | sa-brick-siam, sa-stucco-aged | stucco left on a prang, Wat Mahathat |
| [Bagan, Myanmar, The walls of Thatbyinnyu Temple.jpg](https://commons.wikimedia.org/wiki/File:Bagan,_Myanmar,_The_walls_of_Thatbyinnyu_Temple.jpg) | Vyacheslav Argenberg | CC BY 4.0 | sa-stucco-aged | Thatbyinnyu temple mouldings |
| [S-TN-34 Meenakshi Amman Temple South Gopuram enriched with delicate St](https://commons.wikimedia.org/wiki/File:S-TN-34_Meenakshi_Amman_Temple_South_Gopuram_enriched_with_delicate_Stucco_works.jpg) | MADHURANTHAKAN JAGADEESAN | CC BY-SA 4.0 | sa-gopuram-paint | Madurai south tower, lower tiers (mixed average only) |
| [Lakhori bricks.jpg](https://commons.wikimedia.org/wiki/File:Lakhori_bricks.jpg) | Aloofmanish | CC0 | sa-brick-lakhauri | lakhori herringbone path, mixed brick and dirt |
| [Pachpanna Jhyale Durbar (55 window palace), Bhaktapur Durbar Square.jp](https://commons.wikimedia.org/wiki/File:Pachpanna_Jhyale_Durbar_(55_window_palace),_Bhaktapur_Durbar_Square.jpg) | Shadow Ayush | CC BY-SA 4.0 | sa-brick-nepal, sa-wood-carved | 55 Window Palace, sunlit ground-floor wall (overexposed) |
| [Wat Mahathat Ayutthaya.jpg](https://commons.wikimedia.org/wiki/File:Wat_Mahathat_Ayutthaya.jpg) | Gzzz | CC BY-SA 4.0 | sa-brick-siam | garden walls, Wat Mahathat (dull light) |
| [India - Sights %26 Culture - roof tiles (4039605982).jpg](https://commons.wikimedia.org/wiki/File:India_-_Sights_%26_Culture_-_roof_tiles_(4039605982).jpg) | McKay Savage from London, UK | CC BY 2.0 | sa-tile-country | stacked used country tiles |
| [Dattatreya temple Bhaktapur Nepal.jpg](https://commons.wikimedia.org/wiki/File:Dattatreya_temple_Bhaktapur_Nepal.jpg) | Ms Sarah Welch | CC BY-SA 4.0 | sa-tile-nepal-jhingati | Dattatreya temple, lower roof (colour cast) |
| [Wat Phra Kaew 003.JPG](https://commons.wikimedia.org/wiki/File:Wat_Phra_Kaew_003.JPG) | Luka Krstulović | CC BY-SA 3.0 | sa-tile-siam-glazed | Wat Phra Kaew side roof, scale tiles (18th c. and later renewals) |
| [Roof tiles on the Wat Benchamabophit Dusitwanaram, Bangkok (5420219759](https://commons.wikimedia.org/wiki/File:Roof_tiles_on_the_Wat_Benchamabophit_Dusitwanaram,_Bangkok_(54202197593).jpg) | Mustang Joe | CC0 | sa-tile-siam-glazed | Wat Benchamabophit: round-rib orange tile, about 1900, another type |
| [DSC010 Myanmar Yangon Paya Shw%C3%A9dagon Pagoda Main Golden Stupa (71](https://commons.wikimedia.org/wiki/File:DSC010_Myanmar_Yangon_Paya_Shw%C3%A9dagon_Pagoda_Main_Golden_Stupa_(7181923090).jpg) | DANIEL JULIE from Paris, France | CC BY 2.0 | sa-gilt-stupa | Shwedagon from the terrace, sunlit terraces |
| [Shwedagon Pagoda, Golden stupa 2, Yangon, Myanmar.jpg](https://commons.wikimedia.org/wiki/File:Shwedagon_Pagoda,_Golden_stupa_2,_Yangon,_Myanmar.jpg) | Vyacheslav Argenberg | CC BY 4.0 | sa-gilt-stupa | Shwedagon bell base |
| [Tomb of Shah Rukn-e-Alam, Multan - exterior detail.jpg](https://commons.wikimedia.org/wiki/File:Tomb_of_Shah_Rukn-e-Alam,_Multan_-_exterior_detail.jpg) | Momina Tariq | CC BY-SA 4.0 | sa-tile-multan-blue | Rukn-e-Alam tomb: band of tile, brick and plaster (mixed) |
| [Fort Santiago Wall.JPG](https://commons.wikimedia.org/wiki/File:Fort_Santiago_Wall.JPG) | PillsBILLYdoughboy | CC BY-SA 3.0 | sa-tuff-manila | Fort Santiago wall, upper bare part |
| [The Wall of a Shikumen Building.JPG](https://commons.wikimedia.org/wiki/File:The_Wall_of_a_Shikumen_Building.JPG) | Livelikerw | CC BY-SA 3.0 | ea-brick-grey-shikumen, ea-brick-red | Zhang Yuan, Shanghai: grey brick with red bands and a red brick return, stone-coloured rendered door surrounds |
| [Setouchi Yakisugi.jpg](https://commons.wikimedia.org/wiki/File:Setouchi_Yakisugi.jpg) | Unimoi | CC BY-SA 4.0 | ea-yakisugi | Fresh charred boards close up: silvery black alligator char, bare pale board edges, nails |
| [D%C3%A9tail yakisugi.jpg](https://commons.wikimedia.org/wiki/File:D%C3%A9tail_yakisugi.jpg) | Caroistda | CC BY-SA 4.0 | ea-yakisugi | Old charred board whose soft grain has weathered out: brown ridges, dark grooves |
| [Takashimadaira housing development.jpg](https://commons.wikimedia.org/wiki/File:Takashimadaira_housing_development.jpg) |  | CC BY-SA 3.0 | ea-painted-concrete | Takashimadaira danchi, Tokyo: slab blocks, white gable, cream lift tower, balcony bands; film print with stron |
| [20160121 Sri Lanka 3562 crop Colombo sRGB (25770975705).jpg](https://commons.wikimedia.org/wiki/File:20160121_Sri_Lanka_3562_crop_Colombo_sRGB_(25770975705).jpg) | Dan Lundberg | CC BY-SA 2.0 | sa-stucco-colonial | Colombo arcade: cream stucco, black ledge staining, plants rooted in the cornice, grey-brown patches |
| [Chhatrapati shivaji terminus, esterno 01.jpg](https://commons.wikimedia.org/wiki/File:Chhatrapati_shivaji_terminus,_esterno_01.jpg) | Sailko | CC BY 3.0 | sa-stone-mumbai-buff, sa-tile-mangalore | CST Mumbai: buff stone walls, pale carved dressings, blackened domes and ledges, salmon clay roof, asphalt for |
| [Mangalore tiled roof 20071228.jpg](https://commons.wikimedia.org/wiki/File:Mangalore_tiled_roof_20071228.jpg) | Premkudva | CC BY-SA 3.0 | sa-painted-concrete, sa-tile-mangalore | Mangalore: aged brown-rose and newer salmon interlocking tile roofs, white painted fascia, hazy telephoto |
| [AdobeWallOaxaca.JPG](https://commons.wikimedia.org/wiki/File:AdobeWallOaxaca.JPG) | AlejandroLinaresGarcia | CC BY-SA 4.0 | me-adobe, me-limewash-colonial | long bare adobe wall on a stone plinth with a tile coping, Oaxaca, overcast light |
| [Casa antigua de adobe en Teolocholco, Tlaxcala 01.jpg](https://commons.wikimedia.org/wiki/File:Casa_antigua_de_adobe_en_Teolocholco,_Tlaxcala_01.jpg) | Isaacvp | CC BY-SA 4.0 | me-adobe | adobe house in Tlaxcala, every course legible, rubble top and stone plinth |
| [San Juan Bautista Cuicatlan- adobe wall eroding at edge of an empty lo](https://commons.wikimedia.org/wiki/File:San_Juan_Bautista_Cuicatlan-_adobe_wall_eroding_at_edge_of_an_empty_lot.jpg) | Thayne Tuason | CC BY 4.0 | me-adobe | eroding pebbly red adobe wall, Cuicatlan, Oaxaca |
| [Casa maya.jpg](https://commons.wikimedia.org/wiki/File:Casa_maya.jpg) | JonahGlez | CC BY-SA 4.0 | me-bajareque, me-palm-thatch | red daub wall of a model Maya house, Chichen Itza, shade |
| [Casa Maya - Xa%27anil naj.jpg](https://commons.wikimedia.org/wiki/File:Casa_Maya_-_Xa%27anil_naj.jpg) | Lorenzoitza | CC BY-SA 4.0 | me-bajareque, me-palm-thatch | red daub below, limewash above, round-ended house, overcast |
| [ES Estructura 1 Area 1 Joya Ceren 05 2012 1513.jpg](https://commons.wikimedia.org/wiki/File:ES_Estructura_1_Area_1_Joya_Ceren_05_2012_1513.jpg) | Mariordo (Mario Roberto Duran Ortiz) | CC BY-SA 3.0 | me-bajareque | ochre earth plaster of a 7th-century house, Joya de Ceren; poles stick out of the wall top |
| [MayaHouse.JPG](https://commons.wikimedia.org/wiki/File:MayaHouse.JPG) | Tobias1983 | CC BY-SA 3.0 | me-palm-thatch | sunlit weathered thatch of a Maya house, Yucatan |
| [Palenque Relief.jpg](https://commons.wikimedia.org/wiki/File:Palenque_Relief.jpg) | not given on the file page | CC BY-SA 2.0 | me-lime-stucco, me-stucco-red | unpainted stucco skin of a relief panel, Palenque museum, warm lamp light |
| [CloseupEagleWarriorsTemploMayor.JPG](https://commons.wikimedia.org/wiki/File:CloseupEagleWarriorsTemploMayor.JPG) | Thelmadatter | Public domain | me-lime-stucco | lime-plastered bench with traces of red, House of the Eagles, diffuse light |
| [Tikal Structure 5C-49, Talud-Tablero Temple.jpg](https://commons.wikimedia.org/wiki/File:Tikal_Structure_5C-49,_Talud-Tablero_Temple.jpg) | Steven Newton | CC BY 2.0 | me-lime-stucco, me-limestone-bare-rubble, me-limestone-maya | stair flank that lost its plaster: cream stone, grey-black growth elsewhere, Tikal |
| [Bonampak, Temple of the Murals, musicians (14179847567).jpg](https://commons.wikimedia.org/wiki/File:Bonampak,_Temple_of_the_Murals,_musicians_(14179847567).jpg) | Arian Zwegers from Brussels, Belgium | CC BY 2.0 | me-maya-blue, me-stucco-red | red in an 8th-century wall painting, Bonampak |
| [CPN Rosalila 01.jpg](https://commons.wikimedia.org/wiki/File:CPN_Rosalila_01.jpg) | talk2winik | Public domain | me-stucco-red | full-size REPLICA of Rosalila, Copan museum: shows the colour scheme, not ancient paint |
| [Architectural Detail of Governor%27s Palace - Uxmal Archaeological Sit](https://commons.wikimedia.org/wiki/File:Architectural_Detail_of_Governor%27s_Palace_-_Uxmal_Archaeological_Site_-_Merida_-_Mexico_-_02.jpg) | Adam Jones, Ph.D. | CC BY-SA 3.0 | me-limestone-maya | lower wall of the Governor's Palace, Uxmal, in blue shade: cream and orange blocks, almost no joint |
| [Tezontle de Catedral.jpg](https://commons.wikimedia.org/wiki/File:Tezontle_de_Catedral.jpg) | David Cabrera | CC BY-SA 2.0 | me-tezontle | squared red and dark tezontle with nearly closed joints, Mexico City cathedral, sunlit |
| [Cuadros de Tezontle.jpg](https://commons.wikimedia.org/wiki/File:Cuadros_de_Tezontle.jpg) | David Cabrera | CC BY-SA 2.0 | me-tezontle | grey-brown block close up, pores 1-5 mm, warm light |
| [Palacio Nacional Ciudad de M%C3%A9xico City.jpg](https://commons.wikimedia.org/wiki/File:Palacio_Nacional_Ciudad_de_M%C3%A9xico_City.jpg) | Flickr user Eric Menjívar | CC BY-SA 2.0 | me-cantera, me-tezontle | dark red tezontle between grey-buff cantera frames, National Palace |
| [Templo Mayor 2015 001.jpg](https://commons.wikimedia.org/wiki/File:Templo_Mayor_2015_001.jpg) | Photograph by Mike Peel (www.mikepeel.net). | CC BY-SA 4.0 | me-tezontle | rubble stumps with pale mortar, Templo Mayor |
| [Teotihuacan-Temple of the Feathered Serpent-3035.jpg](https://commons.wikimedia.org/wiki/File:Teotihuacan-Temple_of_the_Feathered_Serpent-3035.jpg) | jschmeling | CC BY 2.0 | me-andesite-basalt, me-tezontle | rounded red and black scoria in lime, core of the Feathered Serpent temple |
| [Gran Pir%C3%A1mide de Cholula, Puebla, M%C3%A9xico, 2013-10-12, DD 14.](https://commons.wikimedia.org/wiki/File:Gran_Pir%C3%A1mide_de_Cholula,_Puebla,_M%C3%A9xico,_2013-10-12,_DD_14.JPG) | Diego Delso | CC BY-SA 3.0 | me-andesite-basalt, me-stucco-floor | rebuilt block talud, Cholula |
| [La Venta Columnas de basalto.jpg](https://commons.wikimedia.org/wiki/File:La_Venta_Columnas_de_basalto.jpg) | Alfonsobouchot | CC BY-SA 4.0 | me-andesite-basalt | row of natural basalt columns from La Venta set in a low wall, museum, diffuse light |
| [Est 17 talud tablero.JPG](https://commons.wikimedia.org/wiki/File:Est_17_talud_tablero.JPG) | Gumr51 | CC BY-SA 4.0 | me-andesite-basalt | rubble tablero over a talud with larger corner slabs; site not named on the page |
| [La Venta Pir%C3%A1mide cara sur.jpg](https://commons.wikimedia.org/wiki/File:La_Venta_Pir%C3%A1mide_cara_sur.jpg) | Alfonsobouchot | Public domain | me-clay-pyramid | dry ground at the foot of the La Venta pyramid |
| [Callecitas de San Miguel de Allende - panoramio.jpg](https://commons.wikimedia.org/wiki/File:Callecitas_de_San_Miguel_de_Allende_-_panoramio.jpg) | diego_cue | CC BY-SA 3.0 | me-cobble-street | worn cobbled street, San Miguel de Allende, overcast |
| [MaciasStreetSMAllende.JPG](https://commons.wikimedia.org/wiki/File:MaciasStreetSMAllende.JPG) | AlejandroLinaresGarcia | CC BY-SA 4.0 | me-cobble-street, me-limewash-colonial | irregular flagstones in blue shade, San Miguel de Allende |
| [Plaza de Santo Domingo.jpg](https://commons.wikimedia.org/wiki/File:Plaza_de_Santo_Domingo.jpg) | YoelResidente | CC BY-SA 4.0 | me-cobble-street | modern grid of volcanic stone slabs, Plaza de Santo Domingo, Mexico City |
| [Detalle de campanario de Catedral de Morelia.JPG](https://commons.wikimedia.org/wiki/File:Detalle_de_campanario_de_Catedral_de_Morelia.JPG) | Octaviocarachure | CC BY-SA 4.0 | me-cantera | sunlit pilaster of the Morelia cathedral tower: pale, only slightly pink |
| [Galer%C3%ADa de arte sacro en San Miguel de Allende.JPG](https://commons.wikimedia.org/wiki/File:Galer%C3%ADa_de_arte_sacro_en_San_Miguel_de_Allende.JPG) | Nan.P.182 | CC BY-SA 4.0 | me-limewash-colonial | yellow wall over a red dado, San Miguel de Allende; red channel clipped |
| [San Cristobal de las Casas.jpg](https://commons.wikimedia.org/wiki/File:San_Cristobal_de_las_Casas.jpg) | Tjeerd Wiersma from Amsterdam, The Netherlands | CC BY 2.0 | me-barrel-tile | aged barrel tiles close up, San Cristobal de las Casas |
| [Tejado en El Quelite, Sinaloa.jpg](https://commons.wikimedia.org/wiki/File:Tejado_en_El_Quelite,_Sinaloa.jpg) | S. Alexis | CC BY-SA 2.0 | me-barrel-tile, me-painted-concrete | tile porch with ends bedded in lime, El Quelite, Sinaloa |
| [Casa de los Azulejos CDMX.jpg](https://commons.wikimedia.org/wiki/File:Casa_de_los_Azulejos_CDMX.jpg) | J.L.Escalante | CC BY-SA 4.0 | me-talavera-tile | blue and white tile panels beside carved grey stone, Casa de los Azulejos |
| [FacadeUriartePuebla.JPG](https://commons.wikimedia.org/wiki/File:FacadeUriartePuebla.JPG) | AlejandroLinaresGarcia | CC BY-SA 4.0 | me-talavera-tile | yellow-blue tile panel with cobalt border, Uriarte, Puebla |
| [UNAM main library building with base pavilion.jpg](https://commons.wikimedia.org/wiki/File:UNAM_main_library_building_with_base_pavilion.jpg) | Daniel Case | CC BY-SA 3.0 | me-pedregal-stone | carved lava wall of the Central Library base |
| [Tianguis del Chopo desde el aire 01.jpg](https://commons.wikimedia.org/wiki/File:Tianguis_del_Chopo_desde_el_aire_01.jpg) | ProtoplasmaKid | CC BY-SA 4.0 | me-painted-concrete, me-tianguis-tarp | faded red painted flat roof from the air, Mexico City |
| [Huaca de la Luna - Ao%C3%BBt 2007.jpg](https://commons.wikimedia.org/wiki/File:Huaca_de_la_Luna_-_Ao%C3%BBt_2007.jpg) | Martin St-Amant (S23678) | CC BY 3.0 | an-adobe, an-adobe-relief | Brick faces at right, mud and painted reliefs; warm white balance |
| [Huaca Sol lou.jpg](https://commons.wikimedia.org/wiki/File:Huaca_Sol_lou.jpg) | not machine-readable on the file page | CC BY-SA 3.0 | an-adobe | Fluted erosion of Huaca del Sol, hazy distance |
| [Huaca 47.jpg](https://commons.wikimedia.org/wiki/File:Huaca_47.jpg) | Philippe Stieffatre | CC BY-SA 3.0 | an-adobe, an-adobe-relief | Bare mud floor in front of the mural |
| [Casa de Sayri T%C3%BApac (Interior).jpg](https://commons.wikimedia.org/wiki/File:Casa_de_Sayri_T%C3%BApac_(Interior).jpg) | James Challco Palomino | CC BY-SA 4.0 | an-adobe-highland, an-clay-plaster, an-ichu-thatch | Inca adobe over fieldstone, sunlit return face |
| [Peru - Cusco 052 - traditional courtyard (6938771030).jpg](https://commons.wikimedia.org/wiki/File:Peru_-_Cusco_052_-_traditional_courtyard_(6938771030).jpg) | McKay Savage from London, UK | CC BY 2.0 | an-adobe-highland, an-quincha, an-whitewash-colonial | Bare mud band where plaster fell |
| [Chan Chan 18.jpg](https://commons.wikimedia.org/wiki/File:Chan_Chan_18.jpg) | MacAllen Brothers | CC BY-SA 2.0 | an-adobe-relief | Geometric relief in two flat levels; warm lamp light, shape only |
| [Adobefishnet.jpg](https://commons.wikimedia.org/wiki/File:Adobefishnet.jpg) | Bruno Girin | CC BY-SA 2.0 | an-adobe-relief | Chan Chan lattice |
| [Cyark Tambo Colorado Rm42 3.jpg](https://commons.wikimedia.org/wiki/File:Cyark_Tambo_Colorado_Rm42_3.jpg) | CyArk | CC BY-SA 3.0 | an-clay-plaster | Band order only (white, red, yellow, white): a digital reconstruction, colours NOT used |
| [Inca wall 1 - Coricancha Peru.jpg](https://commons.wikimedia.org/wiki/File:Inca_wall_1_-_Coricancha_Peru.jpg) | Pethrus | CC BY-SA 4.0 | an-andesite-fitted | Coursed wall; photograph is turned or oblique |
| [CuscoPiedra12angulo.jpg](https://commons.wikimedia.org/wiki/File:CuscoPiedra12angulo.jpg) | Xauxa, Håkan Svensson | CC BY 2.5 | an-andesite-fitted, an-andesite-polygonal | Polygonal neighbour for comparison |
| [Sacsayhuaman-Inca stone.jpg](https://commons.wikimedia.org/wiki/File:Sacsayhuaman-Inca_stone.jpg) | Sharonkuei | CC BY-SA 4.0 | an-limestone-cyclopean | Smooth weathered face |
| [Macchu Picchu Stones 2.jpg](https://commons.wikimedia.org/wiki/File:Macchu_Picchu_Stones_2.jpg) | Riccardo Specchia | CC BY-SA 4.0 | an-granite-machu-picchu | Fine doorway, sheltered jamb |
| [MachuPicchu Residential (pixinn.net).jpg](https://commons.wikimedia.org/wiki/File:MachuPicchu_Residential_(pixinn.net).jpg) | you f- XtoF | CC BY-SA 3.0 | an-granite-machu-picchu, an-pirka | Lichen-covered rough wall, overcast |
| [90 - Machu Picchu - Juin 2009 (cropped).jpg](https://commons.wikimedia.org/wiki/File:90_-_Machu_Picchu_-_Juin_2009_(cropped).jpg) | Martin St-Amant (S23678) | CC BY-SA 3.0 | an-granite-machu-picchu | Three courses of fitted blocks below rubble and niches; tone-mapped, not used for colour |
| [Ollantaytambo Monolithen.jpg](https://commons.wikimedia.org/wiki/File:Ollantaytambo_Monolithen.jpg) | User Wolfgangbeyer on de.wikipedia | CC BY-SA 3.0 | an-rhyolite-ollantaytambo | Right-hand monolith, sun |
| [Tiwanaku 09.jpg](https://commons.wikimedia.org/wiki/File:Tiwanaku_09.jpg) | LBM1948 | CC BY-SA 4.0 | an-sandstone-tiwanaku | Kalasasaya wall, reconstructed in the 20th century |
| [Puma Punku foundation plate joint.JPG](https://commons.wikimedia.org/wiki/File:Puma_Punku_foundation_plate_joint.JPG) | Janikorpi | CC BY-SA 3.0 | an-sandstone-tiwanaku | Paving slab in full sun |
| [Puma Punku H profile wall.JPG](https://commons.wikimedia.org/wiki/File:Puma_Punku_H_profile_wall.JPG) | Janikorpi | CC BY-SA 3.0 | an-andesite-tiwanaku | Row of H-blocks |
| [Chav%C3%ADn de Hu%C3%A1ntar - 51149086708.jpg](https://commons.wikimedia.org/wiki/File:Chav%C3%ADn_de_Hu%C3%A1ntar_-_51149086708.jpg) | Apollo | CC BY 2.0 | an-chavin-ashlar | Distant view: long horizontal courses, low stepped platforms; too far and too processed to measure |
| [Casona Siete angelitos-San Blas Cusco.jpg](https://commons.wikimedia.org/wiki/File:Casona_Siete_angelitos-San_Blas_Cusco.jpg) | Ctan1980 | CC BY-SA 4.0 | an-balcony-timber, an-pirka, an-whitewash-colonial | Plinth stones beside whitewash |
| [Fragmittegmento en Ma%C4%89upik%C4%89uo 01.jpg](https://commons.wikimedia.org/wiki/File:Fragmittegmento_en_Ma%C4%89upik%C4%89uo_01.jpg) | RG72 | CC BY-SA 4.0 | an-ichu-thatch | Underside: lashed poles; lit pole measured |
| [Building a grass roof in Ocra, Chinchaypujio.jpg](https://commons.wikimedia.org/wiki/File:Building_a_grass_roof_in_Ocra,_Chinchaypujio.jpg) | Tobias Deml | CC BY-SA 4.0 | an-ichu-thatch | Poles and brush lashed with grass rope; stylised colours, structure only |
| [Uros3.jpg](https://commons.wikimedia.org/wiki/File:Uros3.jpg) | Cmunozjugo | CC BY-SA 3.0 | an-totora | Roof mat in sun |
| [Island Chief explaining the structure of an Uros Floating Island, with](https://commons.wikimedia.org/wiki/File:Island_Chief_explaining_the_structure_of_an_Uros_Floating_Island,_with_reeds_and_roots_added.jpg) | Tobias Deml | CC BY-SA 4.0 | an-totora | Loose reed floor, close |
| [Part of the Inca Trail.jpg](https://commons.wikimedia.org/wiki/File:Part_of_the_Inca_Trail.jpg) | Mx._Granger | CC0 | an-road-inca | Large flag in front |
| [Inka suspension bridge Qeswachaka DSC 2730.jpg](https://commons.wikimedia.org/wiki/File:Inka_suspension_bridge_Qeswachaka_DSC_2730.jpg) | Aga Khan (IT) | CC BY-SA 4.0 | an-rope-bridge | Side lashing and deck |
| [Centro Hist%C3%B3rico, Cusco, Peru - panoramio (5).jpg](https://commons.wikimedia.org/wiki/File:Centro_Hist%C3%B3rico,_Cusco,_Peru_-_panoramio_(5).jpg) | Heiner Amado Cadillo | CC BY-SA 3.0 | an-clay-tile | Old roof in front, sun |
| [Iglesia de San Juan Bautista en Yanahuara (Arequipa).jpg](https://commons.wikimedia.org/wiki/File:Iglesia_de_San_Juan_Bautista_en_Yanahuara_(Arequipa).jpg) | Fatima Flores | CC BY-SA 4.0 | an-sillar | Tower side wall |
| [Iglesia de la Compa%C3%B1%C3%ADa de Jes%C3%BAs en Arequipa.jpg](https://commons.wikimedia.org/wiki/File:Iglesia_de_la_Compa%C3%B1%C3%ADa_de_Jes%C3%BAs_en_Arequipa.jpg) | Arteyvista | CC BY-SA 4.0 | an-sillar | Tower, low warm sun: bond only |
| [Arequipa, Convento de Santa Catalina, 2023 (47).jpg](https://commons.wikimedia.org/wiki/File:Arequipa,_Convento_de_Santa_Catalina,_2023_(47).jpg) | Draceane | CC BY-SA 4.0 | an-sillar | Red-washed walls, dusk |
| [2017 Lima - Casa del Oidor.jpg](https://commons.wikimedia.org/wiki/File:2017_Lima_-_Casa_del_Oidor.jpg) | Felipe Restrpo Acosta | CC BY-SA 4.0 | an-balcony-timber | Long corner balcony, painted |
| [Villa El Salvador 2024.jpg](https://commons.wikimedia.org/wiki/File:Villa_El_Salvador_2024.jpg) | PCHS-NJROTC | CC BY 4.0 | an-brick-hollow | Bare brick side walls, overcast |
| [Fale on Manono Island.jpg](https://commons.wikimedia.org/wiki/File:Fale_on_Manono_Island.jpg) | Sonja Pieper uploaded to Wikimedia Commons by Teinesavaii | CC BY-SA 2.0 | oc-coral-paving, oc-sugarcane-thatch, oc-timber-post | small open fale; ridge capped with plaited coconut frond; leaf species of the body not stated |
| [(Thatch dwelling in American Samoa) - DPLA - 247009015e9ada62ef9f08c98](https://commons.wikimedia.org/wiki/File:(Thatch_dwelling_in_American_Samoa)_-_DPLA_-_247009015e9ada62ef9f08c9888bd217.jpg) | Carlquist, Sherwin John, 1930-2021 | CC BY 4.0 | oc-sugarcane-thatch | fale afolau, ca 1960s-80s slide; clean close-trimmed thatch and plaited ridge. Strong colour cast: shape only |
| [Beach fale at Falealupo beach, Savai%27i, Samoa - August 2016.jpg](https://commons.wikimedia.org/wiki/File:Beach_fale_at_Falealupo_beach,_Savai%27i,_Samoa_-_August_2016.jpg) | Rickard Törnblad | CC BY-SA 4.0 | oc-coral-paving, oc-modern-fale, oc-pandanus-thatch, oc-woven-blind | beach fale 2016: leaf thatch under a corrugated cap, rolled plaited blinds, painted posts |
| [Pu%CA%BBuhonua o H%C5%8Dnaunau.jpg](https://commons.wikimedia.org/wiki/File:Pu%CA%BBuhonua_o_H%C5%8Dnaunau.jpg) | Carol M. Highsmith | Public domain | oc-coral-paving, oc-lava-rock-wall, oc-palisade, oc-pili-grass-thatch | Hale o Keawe (reconstruction), pale fence, kii, lava walls, coral sand |
| [Hawaiian Hale at Pu%CA%BBuhonua o H%C5%8Dnaunau National Historical Pa](https://commons.wikimedia.org/wiki/File:Hawaiian_Hale_at_Pu%CA%BBuhonua_o_H%C5%8Dnaunau_National_Historical_Park.jpg) | Nnachappa64 | CC BY-SA 4.0 | oc-coral-paving, oc-pili-grass-thatch | two A-frame canoe-type sheds on pale sand |
| [Kowhaiwhai.jpg](https://commons.wikimedia.org/wiki/File:Kowhaiwhai.jpg) | Kahuroa | Public domain | oc-kakaho-reed, oc-kowhaiwhai-rafter | painted rafter of Hotunui with white battens, flax lashing and reed lining |
| [Maori meeting house carvings in Wellington.jpg](https://commons.wikimedia.org/wiki/File:Maori_meeting_house_carvings_in_Wellington.jpg) | tara hunt from San Francisco, USA | CC BY-SA 2.0 | oc-carved-kokowai, oc-kakaho-reed, oc-kowhaiwhai-rafter | ceiling under warm lamps: carved ridge, painted rafters, reed lining |
| [Samoan fale, Lelepa village, Savaii, Samoa 2009.JPG](https://commons.wikimedia.org/wiki/File:Samoan_fale,_Lelepa_village,_Savaii,_Samoa_2009.JPG) | Teinesavaii | CC BY-SA 3.0 | oc-basalt-drystone, oc-iron-roof-painted, oc-modern-fale, oc-woven-blind | 2009 fale tele: green painted corrugated iron, rolled blinds, painted posts, lava-stone base, concrete steps |
| [The Protectors.jpg](https://commons.wikimedia.org/wiki/File:The_Protectors.jpg) | Nnachappa64 | CC BY-SA 4.0 | oc-timber-post | unpainted carved posts, silver grey |
| [00 1563 Rotorua, NZ - Maori Versammlungshaus Rotowhio-Marae.jpg](https://commons.wikimedia.org/wiki/File:00_1563_Rotorua,_NZ_-_Maori_Versammlungshaus_Rotowhio-Marae.jpg) | W. Bulach | CC BY-SA 4.0 | oc-carved-kokowai, oc-weatherboard-painted | Rotorua meeting house in sun: painted carvings, cream boards, pale paving |
| [2018-12-30 161730 Whakarewarewa Thermal Village anagoria.jpg](https://commons.wikimedia.org/wiki/File:2018-12-30_161730_Whakarewarewa_Thermal_Village_anagoria.jpg) | Anagoria | CC BY 3.0 | oc-carved-kokowai, oc-weatherboard-painted | Whakarewarewa: red carvings, cream boards, pale long-run metal roof |
| [Tanenuiarangi.jpg](https://commons.wikimedia.org/wiki/File:Tanenuiarangi.jpg) |  | Public domain | oc-carved-kokowai | painted porch, gloss paint (overexposed, hue only) |
| [Maori Meeting House, Ruatepupuke II - Field Museum of Natural History ](https://commons.wikimedia.org/wiki/File:Maori_Meeting_House,_Ruatepupuke_II_-_Field_Museum_of_Natural_History_-_by_Joy_of_Museums.jpg) | Joyofmuseums | CC BY-SA 4.0 | oc-carved-kokowai | Ruatepupuke II (1881) indoors, warm light: bare and red-stained carvings, painted bargeboards; composition onl |
| [Marae Ti%27i-rua, Mo%27orea, French Polynesia.jpg](https://commons.wikimedia.org/wiki/File:Marae_Ti%27i-rua,_Mo%27orea,_French_Polynesia.jpg) | Pi3.124 | CC BY-SA 4.0 | oc-basalt-drystone | dry-laid wall of rounded stones with flat cap slabs, moss |
| [Mo%27okini heiau.jpg](https://commons.wikimedia.org/wiki/File:Mo%27okini_heiau.jpg) | Mike SEAGER THOMAS | CC BY-SA 4.0 | oc-basalt-drystone | Mo'okini heiau: dry-laid rounded stones |
| [Marae, Raiatea 2.jpg](https://commons.wikimedia.org/wiki/File:Marae,_Raiatea_2.jpg) | Michel-georges bernard | CC BY-SA 3.0 | oc-basalt-drystone, oc-coral-slab | Taputapuatea: upright coral slab, coral-slab ahu, stone paving and boundary wall |
| [Ahu Vinapu 2.jpg](https://commons.wikimedia.org/wiki/File:Ahu_Vinapu_2.jpg) | Jorge Morales Piderit | CC0 | oc-basalt-drystone | Ahu Vinapu against the light: fitted slabs, shape only |
| [Nan Madol 5.jpg](https://commons.wikimedia.org/wiki/File:Nan_Madol_5.jpg) | CT Snow from Hsinchu, Taiwan | CC BY 2.0 | oc-basalt-columnar | walls of long prisms with small stones between |
| [Nan Madol ruins 5.jpg](https://commons.wikimedia.org/wiki/File:Nan_Madol_ruins_5.jpg) | Uhooep | CC BY-SA 4.0 | oc-basalt-columnar | entrance: header/stretcher walls, moss, fallen prisms, reddish-purple dry stone |
| [Detail of a wall constructed of columnar basalt pieces at Nan Madol.jp](https://commons.wikimedia.org/wiki/File:Detail_of_a_wall_constructed_of_columnar_basalt_pieces_at_Nan_Madol.jpg) | Jebrennan | CC BY-SA 4.0 | oc-basalt-columnar | vertical detail: stretchers with rows of prism ends between |
| [2022-1025-manoa-heritage-center-3.jpg](https://commons.wikimedia.org/wiki/File:2022-1025-manoa-heritage-center-3.jpg) | Fuzheado | CC0 | oc-lava-rock-wall | restored heiau wall, angular vesicular stones |
| [Ahu Tahai.jpg](https://commons.wikimedia.org/wiki/File:Ahu_Tahai.jpg) | Picture taken by Bjarte Sorensen. | CC BY-SA 3.0 | oc-scoria-red, oc-tuff-moai | restored moai with pukao and coral eyes |
| [Kneeled moai Easter Island.jpg](https://commons.wikimedia.org/wiki/File:Kneeled_moai_Easter_Island.jpg) | Brocken Inaglory | CC BY-SA 3.0 | oc-tuff-moai | kneeling figure, strong contrast, lichen |
| [Cantera de moais.jpg](https://commons.wikimedia.org/wiki/File:Cantera_de_moais.jpg) | Dropus | CC BY-SA 4.0 | oc-tuff-moai | Rano Raraku quarry, hazy blue cast, not used for colour |
| [Ha%CA%BBamonga %CA%BBa Maui - 2012.jpg](https://commons.wikimedia.org/wiki/File:Ha%CA%BBamonga_%CA%BBa_Maui_-_2012.jpg) | Vilimaka Foliaki | CC BY-SA 2.0 | oc-coral-slab | Ha'amonga 'a Maui: three slabs, lintel sunk in the uprights |
| [(Building in American Samoa) - DPLA - e3b1696910b373557223a553c865e3ab](https://commons.wikimedia.org/wiki/File:(Building_in_American_Samoa)_-_DPLA_-_e3b1696910b373557223a553c865e3ab.jpg) | Carlquist, Sherwin John, 1930-2021 | CC BY 4.0 | oc-coral-paving | fale on stepped pebble terrace, dark slide, shape only |
| [Safotu church - Savai%27i island - Samoa 2007.JPG](https://commons.wikimedia.org/wiki/File:Safotu_church_-_Savai%27i_island_-_Samoa_2007.JPG) | Teinesavaii | CC BY-SA 3.0 | oc-coral-lime-plaster | twin-tower church, lime-white render heavily blackened |
| [Piula Theological College, Upolu island, Samoa, 2009.jpg](https://commons.wikimedia.org/wiki/File:Piula_Theological_College,_Upolu_island,_Samoa,_2009.jpg) | Stephen Glauser | CC BY-SA 2.0 | oc-coral-lime-plaster, oc-modern-fale | freshly painted white college, red roof tiles |
| [Kawaiaha%27o Church.jpg](https://commons.wikimedia.org/wiki/File:Kawaiaha%27o_Church.jpg) | Mark Miller | CC BY-SA 4.0 | oc-coral-block-ashlar | front, tower, white columns |
| [Kawaiaha%27o Church and front gate.jpg](https://commons.wikimedia.org/wiki/File:Kawaiaha%27o_Church_and_front_gate.jpg) | Mark Miller | CC BY-SA 4.0 | oc-coral-block-ashlar | church and plastered street wall |
| [Old Government Buildings - whole.JPG](https://commons.wikimedia.org/wiki/File:Old_Government_Buildings_-_whole.JPG) | User:Ballofstring | CC BY-SA 3.0 | oc-weatherboard-painted | kauri building of 1876 imitating stone, damp overcast day |
| [Meeting house and dwelling at Matapihi Pa ATLIB 197838.png](https://commons.wikimedia.org/wiki/File:Meeting_house_and_dwelling_at_Matapihi_Pa_ATLIB_197838.png) | Godber, Albert Percy, 1875-1949 | Public domain | oc-weatherboard-painted | ca 1924: board-and-iron meeting house and weatherboard cottages (black and white) |
| [Round Samoan houses with blue roofs, Lepea village with Mt Vaea beyond](https://commons.wikimedia.org/wiki/File:Round_Samoan_houses_with_blue_roofs,_Lepea_village_with_Mt_Vaea_beyond.JPG) | Teinesavaii | CC BY-SA 3.0 | oc-iron-roof-painted | Lepea: row of fale with blue iron roofs, red iron behind |
