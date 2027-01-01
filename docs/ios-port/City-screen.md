# City screen

Three versions, all in the game:

| | Where | Options > Display |
|---|---|---|
| **The city fills the screen** (below) | Touch devices, by default | "City fills its screen" on |
| The panels (at the end of this page) | Desktop, and touch devices if wanted | "City fills its screen" off |
| Upstream's | Anywhere | "Classic city screen" on |

# The city fills the screen

The owner on the iPhone 16 Pro: *"This screen is incredibly messy and hard to navigate. The side windows [...] take up massive amounts of
real estate and it's hard to see the main city screen and what to do."* And: *"it's not very clear that the monument is in build."*

Everything here was seen in the sim at iPhone 16 Pro size. **Nothing has run on a device.**
Pictures, before and after for every state: `screenshots/city-screen-phone/`.

![opened, choosing, buying, citizens, buying a tile](screenshots/city-screen-phone/states-land-1.jpg)

Upright: `states-port-1.jpg`, `states-port-2.jpg`. The rest lying: `states-land-2.jpg`. Late game: `late-land.jpg`, `late-port.jpg` (before, after).
German at 150 %: `german-150-land.jpg`, `german-150-port.jpg`. Moving: `choose.gif`, `tiles.gif`.

## What the city got

Share of the window that nothing covers, and how far apart the tiles are that have to be tapped:

| State | Lying, before | after | Upright, before | after |
|---|---|---|---|---|
| Just opened | 43 % | **82 %** | 40 % | **75 %** |
| Choosing what to build | 43 % | **67 %** | 40 % | **62 %** |
| The same, late game with a long queue | 43 % | **61 %** | 40 % | **51 %** |
| Citizens | 44 % | **81 %** | 41 % | **73 %** |
| Buying a tile, and one tapped | 44, 42 % | **81 %** | 41 % | **73 %** |
| List of the buildings | 43 % | **56 %** | 41 % | 40 % |
| Nothing in production | 43 % | **84 %** | 40 % | **77 %** |
| Under siege | 43 % | **82 %** | 40 % | **75 %** |
| Puppet | 42 % | **81 %** | 39 % | **74 %** |
| Tiles apart, 8 citizens | 33 x 34 pt | **51 x 53 pt** | 31 x 33 pt | **51 x 53 pt** |
| Tiles apart, 20 citizens | 36 x 38 pt | **48 x 50 pt** | 36 x 38 pt | **60 x 62 pt** |

"Before" is flattering when lying: part of its 43 % is land left and right of the panels, where the city never is.

## How it works

- **Header.** One line, two upright. Arrows to the other cities, which stay in place whatever the name; citizens in a ring that fills until the next
  one, turns until the borders grow, defence with a health bar if damaged, the yields. A tap on the yields opens where they come from, on the rest the
  details. A yield that changes is green or orange for a moment.
- **Now building.** Name, bar, "0/123", a large "7 turns left" as on the worker's sheet, a ring around the picture whose paler part is what this turn adds,
  and what comes next, numbered. Gold with "Nothing is being built" when nothing is.
- **Choosing.** What is in production is framed at the top and not in the list. A tap adds, the price buys, **i** explains. A price is only there if it can be
  paid now; what stands in the way is on the card. The drawer closes when the choice went into production. It stays when it went into the queue, and
  after buying. "Change" shows the queue with move and remove.
- **Citizens.** A tap sends or frees somebody, a double tap locks. The tile's card has the same as buttons. **Focus** opens focus, growth and specialists
  beside the land.
- **Buy tile.** At most five prices, the best buy in gold with a star, a small coin on all others; each tells its price when tapped. The best has the most
  worth for its price (`TileOffers`, tested), leaving out what culture brings within five turns anyway. Stays until "Done".
- **Going back.** The corner shows an arrow while anything is open, a cross otherwise. One step at a time: card, drawer, mode, city. Back and Esc do the
  same. A tap on the city closes a drawer.
- **Other cities** also by a swipe across the city. What was open stays open. Not on the flat map, where a swipe moves the map.
- A tap on a wonder or public building names it. A tap on the land opens Citizens.
- Resistance, razing, puppet and king day stand as chips below the header. The demanded resource moved to Details, as it is seldom acted on at once.

## For developers

In `cityscreen/phone/`, unless said otherwise:

| File | Job |
|---|---|
| `PhoneCityLayout` | What is open, where it goes, what is left for the city. Implements `CityLayout`, as does `CityPanels` |
| `SummaryBar`, `NowBuilding` | Header and card |
| `BuildDrawer` | The choices. It knows nothing about its place: layout B's rail could take over by replacing what `PhoneCityLayout` does with `build` |
| `CityViews` | The two pictures of the 3D world and the flat map: where they look, taps and swipes |
| `PhoneTileMarkers`, `TileMode`, `TileOffers` | Which marker a tile has in which mode |
| `panels/ProductionActions` | Everything that changes the queue, used by both versions |

- `CityCard`, `CityInfoPanel`, `CityLand` and `StatusChips` are those of the panels, with small switches.
- Map rendering is untouched, only where it looks is new.
- The first picture after a game was loaded came out dark, in the old screen too. It is taken twice now (`CityViews`). Why it is dark is a question for the 3D map.
- **States for pictures**: while `scripts/ui-sim.sh` runs, `SimDriver` (desktop only) takes orders from the file `record.cmd` in the sim's state folder, such as
  `load <file>`, `city <name>`, `queue a,b`, `puppet true`, `open`, `click Citizens`, `measure`.

## Open

1. Not on a device yet: how swipe and double tap feel, and whether the gold card is found at once.
2. Under siege, only the health bar and the fire say so.
3. The list of buildings covers as much as before when upright.
4. At 150 % in landscape a full drawer shows two rows and a bit.
5. Yields are small below the markers. The card of a tile has them large.
6. Suggestion for the sessions that own the 3D cities: scaffolding for what is being built.
7. No camera move onto the city: it is a still picture, and every step would cost a full frame of the 3D map.
8. New texts are in German and French only (`New-strings.md`), and no native speaker has read them.

# How it came about: jobs, principles, mockups

Pictures: `screenshots/city-screen-phone/mockups/`. They are the real game in the sim with real saves, not drawings,
but their buttons did nothing. What was built differs in places.

## What the screen is for

How often is a judgement from the rules and from the saves of the playtests. Nobody has counted taps.

| Rank | Job | How often | Needs |
|---|---|---|---|
| 1 | **See what is being built, choose what comes next**, or buy it | Nearly every visit; the game itself opens the screen for it | Name, progress, turns, queue, choices with effect and price |
| 2 | **See how the city is doing** and go to the next one | Every visit, at a glance | Name, citizens and growth, yields, borders, defence |
| 3 | **Citizens and tiles**: move or lock a citizen, set a focus, buy a tile | Every few visits | The land from above, who works where, prices |
| 4 | Look up a building, specialists, great people, religion | Now and then | Lists |
| 5 | Sell, rename, annex, raze, statistics, bulk production, disable | Rarely | A menu |

Jobs 1 and 2 are the reason for about every visit, and 3 for most of the rest. The old screen gives all five the same weight, all the time.

## What other 4X and strategy games learned

The owner: *"they have hard learned lessons."* Principles only: no art, icons, layouts or texts are taken over.

**How far this can be trusted.** The network here refuses nearly every site, so apart from the CQUI readme and the two Apple pages below
**nothing was read in full**: the rest is what a web search extracted from the linked pages. Much of it is players' opinion, some from betas. No
screenshots could be looked at, so where panels sit in those games is only said where a source says it.

| Game | What it does, or what went wrong | Lesson | For us |
|---|---|---|---|
| Civilization VII | Its interface was the most criticised part at launch, "top priority" for Firaxis ([PC Gamer](https://www.pcgamer.com/games/strategy/as-civilization-7-languishes-with-a-mixed-rating-on-steam-developers-say-theyre-looking-into-feedback-about-its-wildly-unpopular-ui/)). One [analysis](https://blog.woojinkim.org/civilization-7-interface): the city screen takes about 40 % of the display with much empty space, and one has to switch back for every further building bought | Empty panels are what people resent most. Buying must not throw you out | **Adopted**: panels as large as their content. Build and buy are in the same row, and the drawer stays after buying |
| | Reviews: what took two clicks in VI is now in nested menus | Hiding everything is the opposite mistake | **Adopted**: nothing used in most visits is deeper than one tap; the header says the rest |
| Civilization VI | Purchase Tile and Manage Citizens are two switches on the city panel, each with its own view of the land ([wiki](https://civ6.fandom.com/wiki/City)) | Prices and workers are different questions | **Adopted**: two modes |
| | A popular mod [merged the two](https://steamcommunity.com/workshop/filedetails/discussion/1671978687/1841314700720486548) | Going back and forth between them annoys | **Adopted in part**: still two, so that prices do not drown the workers, but the bar switches straight from one to the other |
| | iPhone reviews: a lot of small text ([Gamereactor](https://www.gamereactor.eu/civilization-vi-switch/)); three fingers to close things feels out of place on a phone ([AppleInsider](https://appleinsider.com/articles/18/10/04/hands-on-civilization-vi-in-its-entirety-has-made-its-way-to-the-iphone)) | A desktop layout made smaller is not a phone layout. No secret gestures | **Adopted**: fewer things, not smaller ones; a swipe always has a button that does the same |
| [CQUI](https://github.com/bestekov/cqui), a mod for VI (read) | *"Growth/Production progress is enumerated in the city panel"*, *"Growth/Amenities/Bordergrowth info baked into city banners"*, the production panel *"compressed and reordered"* | What players add themselves: progress in numbers, growth and borders at a glance | **Adopted**: numbers and turns on the card, rings in the header |
| Civilization V | Praised for sparse information without clutter ([Quarter to Three](https://www.quartertothree.com/fp/2016/11/02/civilization-vi-tries-make-best-civilization-v/)), blamed for abstract lists of numbers where the first game showed its citizens ([Scientific Gamer](https://scientificgamer.com/in-praise-of-civilizations-city-view/)) | A city should be seen, not only counted | **Adopted**: the 3D city is the screen, workers are on their tiles |
| Old World | Its designer calls the city screen of early Civ *"opaque and intimidating"* and sees priorities for an AI governor as a warning sign ([notes](https://x.com/SorenJohnson/status/1432778901839831041)) | If only a machine can handle it, it is too complicated | **In part**: placing citizens becomes one tap away and has room. Focus stays, as the rules have it |
| | Tooltips within tooltips are praised; the queue shows nine entries instead of four since an [update](https://mohawkgames.com/2025/02/19/old-world-update-132/) | Explain on demand. Show the whole queue | **Tooltips rejected**, there is no hovering: **i** and holding instead. **Queue adopted** in the drawer; the card shows two and "+3" |
| Humankind | Testers: small, cramped building icons while most of the screen is unused, the often used choices on a second screen ([forum](https://community.amplitude-studios.com/amplitude-studios/humankind/forums/169-game-design/threads/38586-city-management-ui-%E2%80%94-beautiful-but-difficult-to-use)); too many factors at once | Frequent choices need the room | **Adopted**: rows with names, effects and prices. **It speaks against B**, whose cells are small. It also speaks against A's extra tap; the gold card makes that tap obvious |
| Endless Legend 2 | Amplitude found players did not understand priorities and districts, and turned the order round: first choose what, then where, with a recommendation ([1](https://community.amplitude-studios.com/amplitude-studios/endless-legend-2/blogs/996-ui-ux-next-steps), [2](https://community.amplitude-studios.com/amplitude-studios/endless-legend-2/blogs/1007-state-of-the-game-october-2025)) | What before where, and say which is good | **Adopted** where a building needs a tile. For buying land, the cheapest price is on the button |
| Age of Wonders 4 | The list of what is built sits behind a gear, "kinda hidden" ([forum](https://steamcommunity.com/app/1669000/discussions/0/3828666283438561033/)); too many clicks to the queue; a [patch](https://www.gogdb.org/product/1915432764/releasenotes) keeps the panel open after annexing a province | Name the way to things. Let people do the same thing several times | **Adopted**: buttons with words; Buy tile stays until "Done" |
| | Units and buildings have separate queues | | **Rejected**: that is a rule, and Unciv's rules stay |
| The Battle of Polytopia | Everything by single taps; growth is a row of bars right under the city's name ([wiki](https://polytopia.fandom.com/wiki/City)); a balance between what is visible and what is in menus | Growth belongs to the name | **Adopted**: the ring around the number of citizens |
| Northgard on phones | Rebuilt for touch and still cramped on a phone, comfortable on a tablet ([strategygame.org](https://strategygame.org/best-mobile-real-time-strategy-games-for-touch/)) | A phone needs its own layout | **Adopted**: made for the phone first |
| Unciv itself | [#12746](https://github.com/yairm210/Unciv/issues/12746): long city names move the arrows about; [#12341](https://github.com/yairm210/Unciv/pull/12341): a queue that folds up | A button tapped repeatedly must not move | **Adopted**, and a fault of the mockups: there the right arrow moves with the name. It gets a fixed place |

**What this changed in A**, after the pictures were made:
1. The arrows to the previous and next city stay where they are whatever the name.
2. The bar of the two tile modes switches between Citizens and Buy tile without going back first.
3. The drawer stays open after buying.

The choice of A stands. C would repeat what Civilization VII was blamed for, and B what Humankind's testers complained about.

## Principles

| Principle | From |
|---|---|
| The world fills the screen, menus stay legible *"without obscuring other content"* | Apple, [Designing for games](https://developer.apple.com/design/human-interface-guidelines/designing-for-games) |
| Targets of 44 pt by default, text not below 11 pt, safe areas respected | the same |
| A sheet is for one task that belongs to what is behind it; only one at a time; it is as high as it needs to be | Apple, [Sheets](https://developer.apple.com/design/human-interface-guidelines/sheets) |
| Decide what is always visible and what goes into a menu; do not show too much at once | Midjiwan on Polytopia ([interview](https://mobidictum.com/christian-lovstedt-midjiwan-polytopia-minimalism/)) |
| More of the game, less interface; elaborate controls went unused | Hypemasters on a mobile RTS ([article](https://medium.com/hypemasters/mobile-rts-interface-the-story-of-how-hypemasters-rediscovered-the-genre-dc7fbaa5b05c)) |
| Prices, workers and yields answer different questions, so each has a mode of its own | our own screenshots |
| Say it in words: "7 turns left", not a number beside an hourglass | the owner's remark |

The two Apple pages were read in full, the two articles were not, as above.

## Three layouts

![landscape](screenshots/city-screen-phone/mockups/compare-land.jpg)
![upright](screenshots/city-screen-phone/mockups/compare-port.jpg)

Share of the window that no panel covers, measured on the same city:

| State | Now, landscape | A | B | C | Now, upright | A | B | C |
|---|---|---|---|---|---|---|---|---|
| Just opened | 43 % | **85 %** | 73 % | 69 % | 40 % | **76 %** | 71 % | 59 % |
| Choosing, 2 rows | 43 % | 72 % | 73 % | 69 % | 40 % | 66 % | 71 % | 59 % |
| Choosing, late game, long queue | 43 % | 65 % | - | - | - | - | - | - |
| Tile tapped | not measured | 85 % | - | - | not measured | 80 % | - | - |
| Details open | 43 % | 75 % | - | - | 40 % | 72 % | - | - |

"Now" is flattering in landscape: part of its 43 % is land outside the panels, left and right of them, where the city never is.

- **A, drawers (chosen).** The city fills the screen. One line on top, "Now building" bottom left, three buttons bottom right. Each opens
  one thing, as large as its content, and only one at a time.
- **B, a rail.** Choices always lie along the bottom, one tap instead of two. But a cell has no room for what a building does or costs, 30 units
  and buildings mean scrolling sideways, and the rail is there also when nothing has to be chosen.
- **C, one column.** The nearest to today: one panel at the side instead of two. Everything in one place, but a third of the screen is
  taken for good, and mostly empty in the early game. That is what the complaint was about.

**Why A.** It is the only one in which the city is the subject when nothing is to be decided, and the first look falls on city, then on the
card, which says what is going on. The price is one tap more than B for choosing. If that turns out to annoy, B's rail can replace A's drawer without touching
the rest.

## A in detail

![states](screenshots/city-screen-phone/mockups/a-states-land.jpg)
![states upright](screenshots/city-screen-phone/mockups/a-states-port.jpg)

- **Header.** Previous, name, next; citizens in a ring that fills until the next one; turns until the borders grow, likewise; defence, with a health bar if
  damaged; the yields. Upright it takes two lines. A tap opens Details.
- **Now building.** The words "Now building" ("Now training", "Now producing", "Puppet is building"), the name, a bar, "7 turns left · 0/123", and a ring around the picture whose
  pale part is what this turn will add. What comes next is numbered 2, 3, ... With nothing in production the card is **gold: "Nothing is being built"**.
- **Choosing.** What is in production stands apart at the top, framed, and is not in the list below, which is headed "Add to the queue". Queued ones keep
  their number there. A price is shown only where the gold is there. The drawer closes when the choice went into production, and stays when it went into
  the queue or was bought, so that several can be; a tap on the city closes it.
- **Citizens** and **Buy tile** are modes, one tap from each other, with the land from above. Only the second shows prices. One bar at the foot says what to do, and turns into the
  tile's card when one is tapped, so nothing ever lies on the land.
- **One way back.** The corner shows an arrow while something is open and a cross otherwise. "Done" in the bar and Back do the same.
- **What needs a decision is gold**: nothing in production, an idle citizen. A tile that can be paid for only shows its price on the button.

![German, font 150 %](screenshots/city-screen-phone/mockups/a-font150-german.jpg)

## Everything the old screen did, and where it goes

"Yes": done in the sim, and its effect on the game checked where there is one.

| Action or information | Old | A | Tried |
|---|---|---|---|
| Queue something | Row in the left panel | Now building > row | yes |
| What it does, unlocks, needs | **i** or hold | the same | yes |
| Buy with gold | i > card > Buy | Price on the row, or the card | yes |
| Buy with faith and the like | card | card | price seen, not bought |
| Reorder, remove | Queue strip | Now building > Next > Change | yes |
| Add to all cities, to the top, disable, saved promotions | card > ... | the same | menu opened, nothing chosen |
| Pick a tile for a building that needs one | Hint over the map | Hint below the header | yes, with a building altered for it |
| Assign, free, lock a citizen | Citizens tab, tap or double tap | Citizens | yes |
| Focus, avoid growth, reset | Yields, Citizens tab | Citizens > Focus | yes |
| Specialists, great people | Citizens tab | Citizens > Focus, Details > Citizens | yes |
| Buy a tile, buy a ring of tiles | Tap a price > card | Buy tile > tap | yes. A ring is bought without a further question, as before |
| Tile's full text, other city on the tile | card > i | bar > i | the text yes, another city's tile not |
| Growth, borders, resistance, king day, demanded resource, city resources, units | Growth tab, chips | Header, Details > City | yes |
| Buildings, find on the picture, sell | Buildings tab > card | Details > Buildings > card | yes |
| Religion | Religion tab | Details > Religion | yes |
| Statistics, rename, annex, raze, stop razing | Stats, ... | Details > City | yes; the rename window opened, not confirmed |
| Next and previous city | Arrows | Arrows, swipe on the city | yes |
| Leave | X, Back | the same | yes |
| Spying on a foreign city | No production panel | No card, no modes | yes, with espionage switched on for it |
| Keyboard shortcuts | on the widgets | the same | Esc only |

# The panels

Audit item 12. Look and tokens: `Design-system.md`. Screenshots: `screenshots/city-screen/`.

**Idea:** the city's land is the picture, two brass-framed panels stand beside it, and everything that asks for a
decision comes up as one card between them. Panels have a fixed size. Only their contents scroll or switch by tab.

## Landscape (phone: 1184 x 600 units, 1 unit = 0.62 pt)

```
+------------------+---------------------------------+----------------+
| [icon] Library   |   <    * Babylon  21     >      | ...        X   |
|  =====>  4 turns |     [puppet] [demands Salt]     | yields 4 x 2   |
| (o)(o)(o)  Queue |                                 |  tap = focus   |
|------------------|        the city's tiles         |----------------|
| Unit Bldg Wndr + |                                 | City Citz Blt R|
|------------------|     (40g)   (worked)  (next: 5) |----------------|
| [ic] Temple   i  |                                 | growth         |
|      +2  5 turns | +-----------------------------+ | borders        |
| [ic] Market   i  | | card: a build or a tile     | | status         |
| ...scrolls       | | what it does, buy, sell     | | ...scrolls     |
+------------------+-+-----------------------------+-+----------------+
```

## Portrait (600 x 1159 units)

```
+--------------------------------------+
|  <     * Babylon  21     >   ...  X  |
|  80    11    26   273   68   -8   6  |   yields, tap = focus
|       [puppet] [demands Salt]        |
|                                      |
|           the city's tiles           |
|  +--------------------------------+  |
|  | card (over the map)            |  |
|  +--------------------------------+  |
| [   Production   ] [     City     ]  |   one sheet, two faces
| current build    | queue             |
| Units  Buildings  Wonders  Other     |
| rows...                              |
+--------------------------------------+
```

## Behaviour

| Want | Do |
|---|---|
| Queue something | Tap its row. The queue strip above updates at once |
| Know what it does first | Tap **i**, or long-press the row: the card shows the change in this city's yields, upkeep, turns, what it unlocks |
| Reorder, remove | Tap the queue strip: the list below becomes the queue, each row with up, down and remove |
| Buy | On the card: "Buy" with price and currency, grey if unaffordable, always confirmed |
| Bulk actions (all cities, top of queue, disable) | **...** on the card. It is the same menu as before |
| Work or free a tile | Tap the tile while the Citizens tab is open (free tiles show "+"). Otherwise tapping opens its card with the same actions. Double tap locks, whichever tab is open |
| Buy a tile | Tap it, then "Buy" on its card (confirmed). The card stays, so the next one can be tapped right away |
| See more of the map | Landscape: arrow at the foot of either panel. Portrait: tap the open sheet tab. Remembered until the app closes |
| Steer citizens | Tap a yield to favour it; all focus modes are in the Citizens tab |
| Rename, raze, annex, statistics | **...** in the corner. Raze and annex ask first |
| Sell a building | Buildings tab, tap it, "Sell" on its card, confirmed |

Rules:
- Palace is a building, not a wonder. World and national wonders have their own headings.
- Rows and card show the *simulated* change of this city's yields, including percentages and maintenance. Not in it: effects on
  other cities, free gifts on completion, and citizens moving afterwards.
- A queued building keeps its row (with a tick), so rows don't move under a tapping finger.
- Touch targets are 72 units (44 pt) on phones, 48 on iPad and desktop.
- Colours and shapes come from the skin; other skins get plain fallbacks.

## Code

The upstream widgets are untouched and still available: Options > Display > "Classic city screen". That keeps upstream
merges simple. `CityScreen` keeps the map, selection and actions; if the classic layout is off it hands the widgets to
`cityscreen/panels/`:

| File | Job |
|---|---|
| `CityPanels` | Creates and places everything, decides orientation, tells the map which area is free |
| `ProductionPanel`, `CityInfoPanel` | The two panels |
| `CityHeader.kt` (also `CityCornerButtons`, `CityActionsPopup`, `StatusChips`), `YieldsBar` | Name and paging, yields and focus, puppet/resistance/king day/demand |
| `CityCard` | The card for a construction or a tile |
| `CityTileMarkers` | Citizens, prices and the next border tile on the map |
| `ProductionCatalog`, `ConstructionPreview`, `CityNumbers` | Logic without UI: grouping, and the simulated effect of a building. Unit tested |
| `PanelStyle` (theme package) | Sizes and small building blocks |

## Where things went

| Before | Now |
|---|---|
| Garrison icon next to the name | City > Growth > Units, with every other unit in the city including aircraft |
| Unassigned population, reset, avoid growth, focus, specialists, great people | City > Citizens |
| Resistance, king day, demanded and city-wide resources | City > Growth; the urgent ones also as chips on the map |
| Religion | City > Religion, only if there is any |
| Buy buttons above the list | On the card |
| "Exit city" | X in the corner, or Back / Esc (which first closes an open card) |

## Limits

- Markers take no taps themselves, the whole tile does: at least 84 x 72 units at the default zoom. Zooming out makes it smaller.
- Yields show only on worked tiles. Those of free tiles appear with the Citizens tab.
- Confirmation popups keep the shared popup buttons, which are about 50 units high.
- New texts are only in English until translated.

## Why not?

Everything that is disabled says why when it is tapped: `Button.disableWithReason` and `Actor.dimWithReason` in `ui/theme/DisabledReason.kt`.
The reasons for buying are in `BuyButtonFactory.getRejection`, in the order in which the game decides.

After a purchase the card keeps showing what was bought and ignores taps for 0.7 seconds, so that a second tap can't do something else.

## The city in 3D mode

If the world is shown in 3D, so is the city: a still picture of it and its land is behind the panels. "Tiles", or a tap on the picture, switches
to a second picture that looks down on the land its citizens can work, "City view" back. The tiles also come by themselves while citizens are
managed or a tile has to be picked, and stay while tiles are being bought. A tap on a wonder, the palace or a public building tells its name instead
(a tap on that opens its card), and choosing a building in the list shows its name over it. The list marks which buildings can be seen there; one that is not among them is put there when it is chosen. The pictures have no units and do not move.

- `CityLand` draws everything about the tiles on top of the second picture: citizens, yields, prices and outlines, and it
  dims what this city can't work. It is above the picture, so no model can hide a marker. The borders are part of the picture. The markers are those of the flat map (`CityTileMarkers`).
- The `CityTileGroup`s of the flat map still exist. They decide the state of each tile and take the taps `CityLand` passes on; they are just not drawn.
- One fixed view, without panning or zooming. `StillView.centerIn(area, tiles)` makes the tiles the city has, can borrow or can buy just fill
  the free area. With all 37 tiles in it they are smaller than 44 pt, so a tap goes to the nearest tile's middle, wherever it lands. Buying
  always asks first. Folding panels away makes the tiles larger.
- A tile's card is low: name, yields, who works it, and the buttons; **i** opens the full text. It lies where no tile is: in portrait on the panel
  below the map, in landscape over the city's name. There it reaches a little into the map. If the tiles need all the room, the land moves down
  while the card is open, over the strip of the "City view" button, which goes away meanwhile. A double tap counts for the tile of its first tap.
- The status chips are hidden here, they would lie on tiles. The "City view" button goes to one side if no tile is there.
- The flat map with its hexagons remains for when 3D is off or fails, and for the classic layout.
- Both pictures use the same memory, so only one can be shown. While the next is being built, the last one stays.
- "City view": the camera is low and close, about as close as the world map can be zoomed, and aimed so that the town is in the middle of what the panels leave free.
  Borders are left out: `ChunkScenery.decalIndicesWithoutBorders`.
- `StillView` (map3d package) draws it once with `Map3DScene.draw(isBare = true)`. After that every frame only copies it.
- **Memory:** none of its own. It borrows the buffer that the world screen fills anew for each of its frames; checked in the sim that it is
  allocated once, at the same size (1468 x 744 on the phone in landscape: 4.2 MB of colour, plus depth), also after paging through cities and going back.
- It is drawn again when the panels are folded away, and when the app comes back to the front.
- Land that the world screen has not shown yet is built first, about 12 ms per frame, which took 1 to 3 frames in the sim. The backdrop shows meanwhile.
- What is bought or built while the screen is open appears in it the next time the world screen was updated.
- If drawing fails, the flat map is shown.

A fully interactive 3D view here was considered and not done: far tiles would be smaller than 44 pt, and trees and buildings would cover the markers.
