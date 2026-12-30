# Layout sweep: audit items 3, 6 and 7

The sim's default is now the owner's iPhone 16 Pro, see the last section. The sweeps before it were
checked in `scripts/ui-sim.sh` (then iPhone 16: 852x393 pt landscape with 59/59/21 insets, portrait 393x852 with 59/34),
UI scale "Small", English, Gods & Kings. Screenshots are in `screenshots/layout-sweep/`.
Nothing here has run on an iOS device or simulator.

## Fixed

| Screen | Problem | Fix | Before / after |
|---|---|---|---|
| New game | Dropdowns cut off by their column; Map Options column wider than its pane | Select boxes may shrink (with "..."); columns no longer scroll sideways; Advanced Settings header no longer forces a width | `newgame-before.png` / `newgame-after.png` |
| Nation picker | "Personality:" line cut on both sides; floating buttons cover the list ends | Centered markup lines wrap when too wide; padding under lists | `civpicker-before.png` / `civpicker-after.png` |
| Tech tree and other pickers | Description showed two lines against the divider | Bottom pane grows to 25% of the height for long text | `techtree-before.png` / `techtree-after.png` |
| Tech tree | Era header could end up half scrolled off | Snap to the top when centring would cut it | none (not reproduced in the sim) |
| World: right edge | Notifications ran under the tile box; stray empty white square; tall tile box | Notifications clipped to the free region; compact tile box beside the minimap; nothing drawn when empty | `hud-before.png`, `hud-emptybox-before.png` / `hud-after.png` |
| World: safe area | With "Extend to fullscreen", top bar, minimap, tile box, buttons ignored the insets | Positioned from the safe area | `hud-fullscreen-after.png`, `hud-portrait-after.png` |
| World: top bar (phones) | Small yields and superscripts, small targets | One 44 pt row with large yields; tap the turn counter for faith, golden age, policy, year, resources | `hud-before.png` / `hud-after.png`, `topbar-expanded-after.png` |
| World: notifications (phones) | About 9 pt text | Larger scale and padding | `hud-after.png` |
| World: battle preview | Covered the unit panel's next arrow | Shifted right when there is room; tile box hidden meanwhile | `battle-before.png` / `battle-after.png` |
| Victory status (two tabs) | Fifth column and texts ran off screen | Column texts wrap; portrait scrolls with readable columns | `victory-before.png` / `victory-after.png` |
| Options: Multiplayer tab | Dropdowns and "Check connection" cut | Phone popup uses the width iOS already gives it after layout | `options-mp-before.png` / `options-mp-after.png` |
| Overview: Notifications | Turn selector pushed off the right edge as entries loaded | Re-anchored after resizing | none |
| Multiplayer | Subtitle truncated | Wraps | `multiplayer-before.png` / `multiplayer-after.png` |
| City screen, portrait | City name cut to "Per..." | Name may use more width | `city-portrait-before.png` / `city-portrait-after.png` |

## Follow-up round (after the merge with lens-system and ui-quick-wins)

| Screen | Problem | Fix | Screenshot |
|---|---|---|---|
| All popups | About 36 pt right of centre on notched screens | `UncivStage` no longer remembers the pre-inset window size; popups centre in the safe area | `popup-centred-after.png` |
| World: tutorial banner | Covered long notifications | The notification list starts below the banner | `overlaps-before.png` / `overlaps-after.png` |
| World: next turn button | Reported to cover the top notification | Space for its two-line height is always kept free. Not reproduced here | `overlaps-after.png` |
| World: tile box | Could cover a city banner; empty box drew as a tiny square | Phones list terrain only (the long-press card has the rest); hidden when empty. A banner can still pass under it while panning | `overlaps-after.png` |
| World: minimap | Stray line or corner from the viewport frame | Frame is clamped to the minimap (non-wrapping maps) | `overlaps-after.png` |
| World: next turn button | Grey "Next unit" looked disabled | White text | `overlaps-after.png` |
| Phones | Notification, dropdown and collapsible header rows under 44 pt; small tech names | 44 pt rows; 18 unit tech names | `notification-rows-after.png`, `dropdown-after.png`, `section-headers-after.png`, `technodes-after.png` |
| New game, German | Game Options cut on both sides; shuffle checkbox cut | Advanced Settings header may shrink; checkbox text wraps | `newgame-de-before.png` / `newgame-de-after.png` |
| Victory, six tabs | Game speed panel half scrolled off the header | Moves to the empty bottom bar while the game runs | `victory-tabs-before.png` / `victory-tabs-after.png` |

Also walked with nothing to fix: trade offer popup and Trades tab; Resources tab; wonder, war and demand popups; great
person picker; diplomatic vote and result; espionage; spectator world screen; demographics; replay; language picker;
mod details; map editor save and load; multiplayer friends, add friend and add game. German: main menu, world screen,
city screen, overview cities. Popups that need rare game state were opened with a temporary, uncommitted debug hook.

### Tests

`./gradlew :tests:test`: 1308 run, 18 skipped, 1 failure: `LocalModTransferServerTest` needs a private-range IPv4
address and this container only has 192.0.2.2. `TranslationTests.translationParameterExtractionForNestedBracesWorks`
failed once in a full run, then passed alone and on a full rerun, so it is intermittent.

## Third round (Cartographer theme)

| Area | Problem | Fix | Screenshot |
|---|---|---|---|
| Minimap | View frame collapsed to a small box or stray lines after moving | Revealing tiles rebuilds the minimap and nothing told the new one the viewport. It does now; the 3D map draws the trapezoid it really sees | `minimap-frame-3d-after.png` |
| Phones, everywhere | Text buttons, closed dropdowns, checkbox rows, tabs under 44 pt | `ThemeStyles.applyTouchSizes` sets a minimum on the skin's drawables; icon buttons keep their size | `touch-newgame-after.png`, `touch-worldmenu-after.png` |
| Civilopedia | Heading font clipped long entry names | Entry list gets 35% of the width on phones | none |
| City-state screen | Grey inactive bonuses too faint on the panel | Uses the theme's muted text colour | none |
| Map editor | Whole tool drawer painted brass under white text | Skin entry for its background (`build_skin.py`) | `mapeditor-before.png` / `mapeditor-after.png` |
| Multiplayer | Header squeezed, title above its box | Header keeps its height | `multiplayer-theme-before.png` / `multiplayer-theme-after.png` |

Walked with nothing to fix: diplomacy (major civ, city-state, trade and its amount popup), trade offer, wonder and war
popups, battle panel, mod manager, tutorial cards, world menu, city, options, overview cities.

Left for the theme owner: the mod manager and multiplayer screens still use their own navy styles; diplomacy panels take
the nation colour (olive for the Inca); multiplayer's own buttons have fixed heights of about 26 pt and there is no
height left to raise them without reworking that screen; city construction rows are under 44 pt (city screen session);
the expanded tutorial banner runs under the "Pick construction" button (turn button session).

## New game on phones (audit item 20)

"Start new game" (and the same from the world menu and victory screen) opens `QuickSetupScreen` on phones;
iPad, Android and desktop keep the full `NewGameScreen`. "Quickstart" is unchanged.

1. **Civilization** (`quicksetup-civs.png`, `quicksetup-portrait-civs.png`): a "Random" card and one card per nation
   with emblem, leader, ability and unique units, buildings and improvements. A second tap on a chosen card moves on.
2. **Game** (`quicksetup-options.png`): map type, world size, difficulty, speed, number of opponents.
   "Advanced" opens the full screen with these choices kept.

Everything not shown (ruleset and mods, victory types, city states, map shape, ...) stays as last used. Multiplayer is
switched off and scenario or saved maps become Pangaea here; both are set up under "Advanced". For a leader portrait,
return it from `NationCard.leaderArt()`. New strings are in `template.properties` but have no translations yet.

## Empire overview on phones (audit item 15)

- **Empire** tab, first and opened by default: what needs attention (no construction, resistance, razing, tech,
  policy, unhappiness, supply, idle units), the cities, and gold, science, culture, happiness and faith with their
  largest sources. Rows and card headers jump to the city, picker or tab (`overview-empire.png`, `-portrait.png`).
- Tab icons sit above short captions, so all ten fit a landscape phone; portrait scrolls sideways.
- **Cities** and **Units** use `PhoneSortableTable`: fixed header and first column, 44 pt rows, captioned columns,
  the sorted column highlighted with an arrow. Default sort: cities by population, units by name. A tap on a row
  opens the city or shows the unit on the map (`overview-units-sorted.png`).
- Other tabs keep their old layout. iPad, Android and desktop are unchanged apart from the sort-state fix:
  the last tab is now remembered by name, and an empty tab is no longer opened as a blank page.

The other list tabs followed later, see "Audit leftovers".

## Items 6-7: secondary screens under the theme

Checked in the sim in landscape (852x393) and portrait (393x852). Screenshots in `screenshots/layout-sweep/`.
All size changes apply to phones only (`Display.isPhoneSized()`).

| Screen | Problem | Fix |
|---|---|---|
| Mod manager | own navy styles | theme colours and button styles |
| Multiplayer | own navy styles, buttons under 44pt, details panel clipped | theme colours, 44pt, details scroll, stacked in portrait |
| Civilopedia | names cut off in portrait | wider list, smaller font |
| Promotion picker | nodes under 44pt | 44pt minimum height |
| Great person | charcoal icons invisible on dark buttons, buttons under 44pt | theme text colour, 44pt |
| Espionage | city column cut off in portrait, "Move" under 44pt | panes stacked in portrait, 44pt, rebuilds on rotation |
| Policy | nodes about 31pt, "Adopt" about 20pt | 44pt nodes and buttons, lock pinned to the right edge |
| Found religion | belief and rename buttons under 44pt, dark red type label | 44pt, lighter label |
| Save / load game | autosaves checkbox, name field and load-screen buttons (including iCloud) under 44pt | 44pt |

Seen with no change needed: pantheon picker, victory screen, world menu.

Not covered: enhance-religion variant, diplomatic vote and other end-game popups. Policy and promotion trees scroll
in both directions on phones; that is expected.

## Playtest 3 findings

| Finding | Fix |
|---|---|
| Closing "Advanced" dropped to the main menu and lost the choices | "Advanced" opens on top of the setup step; Back returns with the choices, including changes made there |
| Tapping the chosen civilization again skipped ahead, and a double tap on "Next" started a game | tap-again shortcut removed; "Start game!" ignores taps for 0.6s after it appears |
| Promotion picker in black and green | theme colours (`ThemeStyles.applyInputs`, two new named colours in the Cartographer skin) |
| Neon green victory tile | the theme's selected/unselected button images |
| Pantheon description cut off | the bottom bar now grows with whatever the description pane holds |
| Plain white battle panel border | theme line colour (not screenshotted) |

Known limit: "Reset to defaults" inside "Advanced" creates a new setup, so Back shows the choices from before the reset.

## Playtest 4 findings and sweep of the merged build

| Finding | Fix |
|---|---|
| Cities tab: "We Love The King Day" header clipped once sorted by it | the wrapped caption gets its width before the header height is measured |
| Leader card (game intro and other leader popups): name crowding the coin, speech cut in a narrow column | portrait phones stack the coin above the text (`LeaderStrip`) |

Dropdown rows in Options measure about 45pt. Swept in both orientations: world HUD, city, diplomacy, tech tree,
policies, moments (tech researched in landscape, war declaration), overview, options.

Open: in portrait, the alert toast ("We have encountered ...") covers the Policies and Diplomacy chips while shown.

## Playtest 5 (late game) and the leader portraits

| Finding | Fix |
|---|---|
| Victory/defeat screen, portrait: result cut off, Diplomatic column off-screen | two columns per row, result above the tabs (Our status and Global status) |
| Overview > Units: the open supply box left one unit row | starts folded on phones; its warning icon stays |
| Overview > Politics: columns clipped | tighter rows on phones; portrait phones get one block per civilization |
| Diplomacy: selected civ half hidden in the strip | the panel is laid out before scrolling to it |
| Nuclear Plant grey with no reason | `ProductionPanel` shows the message for missing resources too |
| Revoking protection hid its 20 influence cost | on the button and in the confirmation |
| iPad 4:3 landscape: New game columns clipped | stacked below 900 stage units (iOS uses the Small screen size on iPad too) |
| iPad: "Offer friendship" truncated | two action columns when the desk is narrow |
| Civilopedia: long names cut on a portrait iPad; centred line drawn over its link icon | wider list; the line keeps clear of its icons |

Portraits seen on iPhone (both orientations) and iPad 4:3: diplomacy, first contact popup, Civilopedia nation page,
new-game cards (phone; tablets have no cards). The iPad modes are new: `scripts/ui-sim.sh start ipad|ipad-portrait`.

## iPad sweep

Both orientations with `scripts/ui-sim.sh start ipad|ipad-portrait` (tablet layouts with iPad safe insets).
Screenshots: `screenshots/ipad/`.

| Finding | Fix |
|---|---|
| Overview > Politics clipped | one block per civilization below 900 stage units |
| Victory/defeat, portrait: Diplomatic column off-screen, result cut | the two-column layout applies to any portrait screen |
| Espionage, portrait: city column cut | panes stack on any portrait screen |
| Multiplayer: header buttons over the server row | header and server row are not squeezed below their buttons |
| New game: slider values drawn over the row above | more room above the sliders |
| Trade desk: "Declare war on The Netherlands" and similar cut off | offers shrink a little, then wrap; rows grow with them |
| City, portrait: the building card showed two lines of its text | lower production sheet on tablets, the card may cover the chips |

## Options popup

- Full width below 900 stage units (iPad both ways), also after the iOS resize path.
- Checkbox labels and row labels wrap where they would not fit; async sound dropdowns keep a fixed width.
- Arrows on the tab row while there are more tabs to a side (`SidewaysHint`, shared with the new-game screen).
- Slider values have their own room above the knob.

## Playtest 6 (iPhone)

Screenshots: `screenshots/playtest6/`.

| Finding | Cause and fix |
|---|---|
| Options tabs lit without opening, two lit at once | themed tab buttons kept the default hover image, which a drag leaves on; none on phones now (`ThemeStyles.setBackground`) |
| Tab arrows did nothing and covered names | they are buttons now, in strips of their own, hidden at their end (`SidewaysHint`) |
| Slider +/- about 13pt, values over the knob | on phones the buttons and the track are 72 units high; the value sits above the knob |
| Lens chips covered "More" | the lens bar was sized before the action bar was updated |
| Tutorial button unlabelled and off its row | a labelled chip on the chip row |
| "1 turns to ..." | singular strings |
| Gold amount blank after "+5" | the themed cursor was wide enough to cover a single digit, and sat in front of it. The value was right: "+5" stops at their maximum |

Measured touch areas (portrait / landscape): slider +/- 47x47 / 51x51pt, tab arrows 47x64 / 51x69pt.

Not changed: notification icons can cover a city banner near the right edge. Banners belong to the map and move
with it, so panning clears them.

## Playtest 7 (modern-era war)

Screenshots: `screenshots/playtest7/`.

| Finding | Fix |
|---|---|
| City capture: Raze below the fold | phones lay the choices out side by side (landscape) or compactly (portrait), all visible |
| Tutorial cards over controls, returning | cards of other screens wait for the map; a shown card counts as seen |
| Policy panel over a column | phones show whole columns beside the panel, with arrows that page them |
| Black icons on dark discs | unit icons in the notification column are white; "Choose a promotion" gets a light disc (its art is black) |
| Espionage: bare table, 33pt arrows | themed panels and headings, 44pt Move, arrow and coup buttons |
| "the the production" | fixed in the key, the template and every translation file |
| `ui-sim.sh stop` killed every sim | each sim's app is tagged `-Dunciv.simId`; each checkout takes its own free display (`UI_SIM_ID` to split further) |

## Toast time-out under on-demand rendering

The alert toast ("We have encountered ...") was timed by a Scene2D action. `Stage.act()` counts at most 1/30 s per
drawn frame, so on a slow device it stayed as long as it took to draw the frames. It is now timed by the clock, with
a `Timer` that requests the frame where it is due. Sim timings for a 4 s toast (plus 0.4 s fade), no input:

| Case | Before | After |
|---|---|---|
| 2D | 4.4 s, 795 frames | 4.4 s, 64 frames |
| 3D, ambient 15 fps | 4.4 s, 191 frames | not re-timed |
| 3D, idle | 4.4 s, 192 frames | 4.5 s, 16 frames |
| 2D at about 3 fps | 41 s, 134 frames | 5.0 s, 3 frames |
| 3D at about 3 fps | 44 s, 134 frames | 5.0 s, 12 frames |
| 3D idle at about 3 fps | not timed | 5.0 s, 3 frames |

"About 3 fps" is a temporary 300 ms sleep per frame.

## Playtest 8

Phone, both orientations. Before and after: `screenshots/playtest8/portrait-before-after.jpg` (top row before) and
`screenshots/playtest8/landscape-before-after.jpg` (left column before). Columns/rows: long unit name, city stats,
battle table, Golden Age, natural wonder, advanced new game, free great person.

1. Buttons anchored to the map (move confirm, aircraft) stay outside the HUD and inside the safe area (`HudClearTable`).
2. Unit panel arrows keep their place and long names are cut with an ellipsis. On touch, renaming takes a long press.
3. City stats, spy table, great person choice, promotion tree and improvement picker fit a portrait phone.
4. The phone battle table is compact (modifiers behind "Details") and docks clear of both fighters, the turn button,
   the HUD and city banners. It was also left half faded in (`clear()` cancelled the fade), which is fixed.
5. Messages move aside from city banners; notification icons over a banner turn translucent.
6. Advanced new game in landscape fits its three columns.
7. The map is drawn under the safe areas by default.
8. Banner text is lightened or darkened only as far as needed for 4.5:1 on the civ's colour.
9. Tutorial cards show their first sentence in full, use touch wording and drop the old 2D screenshots. The Golden
   Age and natural wonder banners use themed emblems.

### Main menu picture

With the 3D map on, the menu shows a render of our own 3D world instead of the paper chart and its 2D map
(`screenshots/playtest8/menu-3d.jpg`; scene and camera in `tools/menu-still/`). One crop per orientation, no
animation, so an idle menu still draws nothing.

### To confirm on an iPhone with a Dynamic Island

"Extend to fullscreen" (Options, Display) is now on by default. It also turns on for an existing install: the old
default, off, was never written to the settings file. The simulator emulates iPhone 16 insets (portrait: 59 pt top,
34 pt bottom; landscape: 59 pt each side, 21 pt bottom); the device uses whatever iOS reports. The status bar is
hidden. Expected, and not yet seen on a device:

- **Portrait, world screen:** the top bar's colour runs up behind the Dynamic Island, with the menu button, emblem,
  turn and Overview below it. The map runs down to the bottom edge behind the home indicator. No black bars.
- **Landscape, world screen:** the map runs to both short edges, including around the Dynamic Island, and behind the
  home indicator. The island covers a little map on one side; no button or text should be under it, whichever way the
  phone is turned. The top bar spans the full width.
- **Other screens:** backgrounds and dimming reach every edge, content stays inside the insets.
- **If something is wrong:** turning "Extend to fullscreen" off brings the old letterboxed layout back.

### Checked on the 3D map (portrait)

Move button and aircraft buttons panned under the tutorial chips, and "New step" beside Undo. This found two faults,
both fixed: the move button bounced between the two chips and stayed under them, and short unit names were cut off
("Perse...") because the turn button had not been placed yet when the name's width was worked out.

## Playtest 9

Phone, 3D map, both orientations. Before: the playtest frames in `screenshots/playtest9/`. After:
`screenshots/playtest9/fixed-portrait.jpg`, `fixed-landscape.jpg`, `fixed-lenses-portrait.jpg`.

- **Lens chips drawn again.** The minimap holder's `act()` was empty, so their fade-in never ran (`OneActorActs`).
- Capture popup: columns are sized from the safe area (popups in general now are).
- Unit health is its own "Health 55" in the unit panel on touch devices, not the end of a name that gets cut.
- Overlaps: the battle table keeps a wider berth around both fighters and the close button clear of the names; the
  tile card of the portrait city screen lies at the foot, below the sheet's tabs; messages move off the tile card
  (and, a fault since playtest 8, are no longer pushed back to the top on every frame); the tutorial card stays above
  the Lenses chip; top-left chips turn translucent over a city banner.
- "Pick construction" opens the Production side of the city screen.
- Tutorial headlines do not end at "Mt."; the research banner is centred; overview tabs are one height; phones get
  themed improvement cards; the chip is always called "Tutorial"; "1 turn" in save names.
- Sell already asks for confirmation.
- "Error reading settings file": an autosave read the file while it was being rewritten. It is now replaced
  atomically and read under the same lock.

## Audit leftovers

Phone, 3D map, both orientations. Screenshots: `screenshots/audit-leftovers/`.

- **Low Power Mode (audit 23):** `PlatformDisplay.isLowPowerMode()` (iOS reads `NSProcessInfo`; the sim has
  `UI_SIM_LOW_POWER=1`). While it is on there is no ambient 3D motion, leaders are still paintings and continuous
  rendering is off; the player's settings are kept. It is looked at again on each return to the foreground.
- **Overview (audit 15):** Resources, Politics, Trades and Wonders are `PhoneSortableTable`s on phones
  (`PhoneColumn`). The sort order is not remembered between visits, unlike Cities and Units.
- **Tile card (audit 3):** keeps clear of an open tutorial banner, scrolling if the space below it is small.
- **Top bar (audit 7):** the expanded row shows the current era.
- **Clipping (audit 6):** "Last refreshed" in multiplayer is whole (stacked with the state in portrait). Seen with
  nothing to fix: diplomatic vote and its result, enhance religion, city-state, unit upgrade, defeat speech.

## Playtest 10

Before pictures are in `screenshots/playtest10/`, after pictures in `screenshots/playtest10-layout/`.

| Problem | Fix |
|---|---|
| Notification column drawn over the tile and settler cards, X dead | the column only moves to just below the battle table (`moveJustBelow`); side cards dock beside it; X is 44pt. `CardHitOrderTest` |
| Toasts were empty boxes (3D world's fix) | a popup that does not fill the screen gets no safe area padding. `PopupSafeAreaTest` |
| Unit stats cut off or running under the turn button | fixed slots that wrap (`StatSlots`), health as bar and number; long names shrink before they are cut |
| Tech banner centred over the tree | centred on the screen when its text fits beside the panel |
| Nuke table X on the name | name row keeps clear of the corner |
| Tutorial sentence cut at 200 characters, card counted as seen unseen | never cut (smaller, wider when long); seen once it was on screen with no popup over it |
| "Reassign worked tiles" never completed | freeing a tile counts too |
| Empty action slots and faint disabled buttons | empty slots invisible (and tappable through), disabled buttons solid with faded content |
| "a 8-turn" | "an" before 8, 11, 18, 8x in English |
| 3D map under "Experimental" at the bottom | first section of Display |
| Taps near a city hit its name plate | with a unit that can reach the tile under the plate this turn, the tap goes to the tile |
| Two sims on `:99` | `ui-sim.sh` takes a free display, refuses one in use |

## Big maps (stress test)

Before pictures are in `screenshots/bigmap/`, after pictures in `screenshots/bigmap-fixes/` (20 civilizations,
invented history: the lines are straight and drop to the live value at the last turn).

| Problem | Fix |
|---|---|
| Every quick turn kept the old world screen and its game (heap 588 MB after 39 turns, Large map) | waits go through `ScreenTimer`, which never reschedules for a screen that is not shown (69 MB after 40). `ScreenTimerTest` |
| 19 chart lines that cannot be told apart | names at the line ends, a tap on one highlights it; own line double width with a light outline; others fade with more than 8. Portrait puts the chart above the list |
| Own civilization lost among 20 | own entry pinned under each title in Rankings, and on top of the Politics table on phones |
| Big maps started with 6 city-states | choosing a size sets civilizations and city-states as in Civ V (4/8, 6/12, 8/16, 10/20, 12/24); both can still be changed |
| Custom sizes above Huge | a note about turn time and memory |
| Lots of civilizations wanted | "World density" beside the size, remembered: Crowded is 6/10, 9/14, 12/18, 16/24, 20/30 (Tiny to Huge), as far as the ruleset has nations; random civilizations fill the places |
| A city plate under a map button | one rule for buttons and notification icons (`overBannerAlpha`): they stay and keep their taps, and turn faint where they hide more than 15% of a plate |

## Playtest 11

Before pictures are in `screenshots/playtest11/`, after pictures in `screenshots/playtest11-fixes/`.

| Problem | Fix |
|---|---|
| Crash on tapping or dragging the map with an aircraft or nuke selected | the plate-tap check skips air units and never throws (`PlateTap.kt`, `PlateTapTest`) |
| Long unit names cut | smaller, then on two lines, never cut (`fitName`, `NameFitTest`) |
| Damaged aircraft stats over the card edge | the city card's cell padding no longer leaks into the unit card; a margin to the frame |
| Relations panel pushed off its edge by many allies | rows of civilizations wrap |
| Relations wheel unreadable with 20 civilizations | above 8 it shows one civilization's links (yours first); tap it again for all |
| Victory screen under the notch, replay map cut | `TabbedPager` takes its limit from the screen it is for, the pages size themselves from it too |
| A war declared by a quick second tap | "This means war" asks first |
| Buttons faded to 30% most of the time on a crowded map | buttons stay solid, the name plate under them dims (`plateAlpha`) |
| No word on Low Power Mode in Options | a line under the 3D map settings |
| Android and mouse wording; old repository link | reworded or hidden on phones; links to this repository |
| Pinned Politics row as tall as the screen late in a game | capped, tall cells stay empty there |

## Playtest 12

Before pictures are in `screenshots/playtest12/`, after pictures in `screenshots/playtest12-fixes/`.

| Problem | Fix |
|---|---|
| A unit on a city tile under the notification column | the row of units wraps beside the column |
| An enlarged and shrunk minimap over the turn button | the screen places it again after a resize |
| The war question ran off both edges | it wraps; "This means war" is set apart below "Very well" and takes no tap for 0.8 s |
| Politics rows as tall as the screen, own row twice | phones show a count and a few icons per kind of relation; upright only civilization, score and relations, so nothing is cut; the pinned row is not repeated |
| Replay map of a Huge map cut off | all of it fits, pinch and drag to look closer (`FitAndZoom`) |
| Dimmed plates hard to read | on the 3D map a plate slides clear of the buttons, the unit card's close button, other plates and the top bar, with a line back towards its city (`plateShift`); with no room within reach it stays. The 2D map still dims |
| Nuke card too large, list cut without a hint | a few lines and "n more"; it takes the unit card's place, the unit actions ride on top of it |
| Action buttons shifting between units | fortify and sleep share one fixed place beside Skip, so only the first place is ever commonly empty |
| Small ones | notification dropdown on its own row upright; chart lines in the lighter nation color; "X: thinking..."; Demographics and Rankings show the same figure (end of last turn, live once the game is over) |

## Playtest 13

Before pictures are in `screenshots/playtest13/`, after pictures in `screenshots/playtest13-fixes/`.

| Problem | Fix |
|---|---|
| A large minimap pushed Lenses off the screen or over the unit card | the size is limited to the room beside Lenses (and the unit card in landscape) |
| The enlarge arrows did nothing | a tap goes through small, middle and large; the size is saved |
| City names cut by the screen edge or squeezed under buttons | a plate is shown whole and clear or not at all (`plateShift`, `CityButton.isCrowdedOut`). Far-view names belong to the 3D map and are unchanged |
| Action row and arrows moving with the unit card's height | one height on touch devices, header hung from the top, stat columns fixed so wide entries no longer push the rows to the frame |
| Options coming back after switching 3D | no taps while the world reloads, only the newest reload reopens the popup |
| A tap on the minimap with a city selected opened a bombard card | it only moves the view |
| No way out of the victory screen | "Main menu" |
| New player | city happiness is marked "City"; a city selection ends with the turn; the queue strip says "Nothing queued after it"; units and buildings switched off by the game's settings are not listed in the tech tree |
| Demographics scrolling sideways | on phones the categories are the rows |

## Early-game sweep, upright phone

Every screen reachable in the first 30 turns of a new game, captured before and after in
`screenshots/sweep-early/` (`before-portrait.jpg`, `after-portrait.jpg`). Each was also checked in the sim for
tap targets under 44pt (by probing hit points), things outside the safe area and labels that do not fit.

| Found | Fix |
|---|---|
| Overview's Science and Culture rows opened the old pickers | they open the same tech and policy trees as the map |
| Close and search circles 32pt, card close button 26pt, minimap arrows 26pt | a 44pt touch area around them, drawn size unchanged (`widenTouch`) |
| Unit card arrows 29pt high, music buttons 36pt apart, Overview button 41pt | taller touch areas |
| City yields, overview tabs, unit names, notification rows, pantheon rows, trade goods under 44pt | at least 44pt |
| "Only available when religion is enabled" in descriptions | not shown: without religion the thing is not listed anyway |

Nothing was found outside the safe area. Left as they are: the unit card's small portrait and name (they lead to
the Civilopedia and renaming), the status column's sort header in the city table (36pt wide, 53pt high), the era
band in the tech tree (24pt, a shortcut only), and wide tables that scroll sideways.

## Early-game sweep, second pass (both orientations)

Sheets in `screenshots/sweep-early-2/`, eight screens per image at phone size: `before-portrait-*`,
`after-portrait-*`, `before-landscape-*`, `after-landscape-*`.

**Text size** (`Fonts.legible`): on phones body text is 20 units (13pt), other running text at least 17 (11pt);
badge numbers under 13 and labels on the map (`atMapSize`) are unchanged. This touches every screen with
default-size text; great person descriptions were also raised from secondary to body size.

| Found | Fix |
|---|---|
| Overview tables: a few rows on an empty page, scrolling sideways | `PhoneSortableTable` shows cards upright, and sideways when its columns do not fit; "Sort by" replaces the headers there (Cities, Units, Wonders, Resources, Trades, Politics) |
| Load game: two narrow columns upright | one list across, the chosen save below; rebuilt on rotation |
| Unit card arrows, portrait and name under 44pt | header row 68 units, card 160 high, still one height for everything |
| Era band in the tech tree 24pt; unit and building rows in its panel 37pt; pictures in city cards | 44pt |
| Narrow sort headers in the landscape tables | at least 44pt wide |

Left: in landscape the policy cards shrink "Representation" to about 9.5pt and let two-line names run slightly
low (taller cards push "Close" off the screen, wider names collide); the leader's introduction and the
civilization cards scroll to show the rest, as before.

## Playtest 14

Before pictures are in `screenshots/playtest14/`, after pictures in `screenshots/playtest14-fixes/`.

| Problem | Fix |
|---|---|
| City plates on long white sticks | (replaced in playtest 15) a thin tether in the city's color to the city, while the plate is within its own width of it; further off, or where a line would run under a button, an arrow at the plate pointing to the city (`tether-and-arrow-forced.jpg`) |
| Plate under the top buttons sideways | fixed in the 3D world branch (a refreshed plate jumped back); seen gone |
| Badges piling up around battles | with more than 16 unit flags in view all are drawn at 0.68, until 12 or less; the chosen unit and the enemies it can reach (range, or movement + 1) stay full size |
| Religion tab cut off, Stats a narrow column | religion icons wrap; upright, each table of figures runs across the screen |
| Civilopedia in two half columns upright | list above, text below |
| Policy names at 9.5pt sideways | narrower detail panel, two lines at 11pt, cards scroll if they get too high |
| Victory screen sideways: speed and turns cut off | with difficulty at the start of the header |
| Card captions with nothing under them | left out |

The other screens (map editor, mods, multiplayer, game setup, victory pages, espionage, religion, great person)
were looked at with the larger text in both orientations: `other-screens-*`.

## Playtest 15

Pictures in `screenshots/playtest15-fixes/`; `plates-*` are before and after (left and right upright, top and bottom sideways).

| Finding | Done |
|---|---|
| Plates on long sticks, pointing the wrong way, jumping when a card opens, far from their city | new rule, see "City name plates" in `3D-architecture.md`: directly above the city, else a chip, else hidden |
| Plates cover units behind them | chips cover far less; numbers in the same section |
| A plate tap offered a move; the plane count did nothing | plate tap selects the city (still attacks a target behind it); the count lists the aircraft |
| Attack card at a new place for every target; full card for "Out of range" | one place above the unit panel; a one-line message instead of the card |
| Leader's face cut in half at the start of a game sideways | at the top of the speech |
| "Technologi / es" | words are never broken on the HUD chips and unit actions |
| "ConstructionIcon" on the city cards | no caption |
| Second row of allies cut off | one row, the rest behind "+N" |
| Tab strips cut within a word | a tab cut at the edge has no caption |

Hidden plates are the price of the rule: with a unit selected, a city under its action buttons has no name.

## Playtest 16

Pictures in `screenshots/playtest16-fixes/`.

| Finding | Done |
|---|---|
| A plate above the minimap took no taps | unseen touch areas (minimap's resize corner, unit panel's close button) give way to a city's name |
| Unit bubbles over city names | bubbles keep off plates as off buttons; more than 4 units go in a strip above the unit panel |
| Chips partly under the minimap | its frame counts as HUD |
| No name for seconds after a bomb | plates come back as the fireball fades |
| Minimap, Lenses and round buttons jumped when a unit was selected | upright they always leave room for the row of actions |
| A worker's badge selected the tank below it | a badge selects its own unit |
| "Trade routes", "Create M..." cut | two lines; "Create" |
| Intro went on below the edge without saying so | scroll bar |
| Damage numbers under the round buttons | they step aside, towards the middle (`damage-numbers-beside-buttons.jpg`) |
| Capital plates against palaces | at three zooms the dome stays in view (`capitals-three-zooms.jpg`) |

A name missing beside the round buttons or under the top bar is the rule: centred over its city, not even the chip fits there.

## Playtest 17

Pictures in `screenshots/playtest17-fixes/`.

| Finding | Done |
|---|---|
| Task banner, tip and site card stacked over the land | a phone shows one at a time; the tip lies low above the unit panel; the banner is slim, without the picture of the button |
| Advanced options cut off; a Keys tab | the desktop-only translation row is not on phones, the autosave label wraps; no Keys tab on phones |
| "Civil Service 46" out of its chip, then the turns over the name | turns beside the icon, the name on up to two lines (`tech-chip-long-names.jpg`) |
| Great Prophet's strength on their movement | a long number takes two slots |
| Actions under Lenses beside the nuke card | no action row while that card is up |
| City name over the selected unit | dimmed |
| Building label on a unit bubble | labels keep off the bubbles |
| Capital plate against the dome at closest zoom | all plates a little higher |
| Religion pickers in the old look, chosen looking disabled, "Choose a Religion" | cards as in the other pickers, chosen in brass, "Found …" |
| Vatican City without a name sideways | the rule: centred, even the chip would reach under Diplomacy |
| Follow-up: belief text cut off below the cards | not shown on phones, the card says it |
| Follow-up: red and green cards unexplained | "Taken by …", "Picked", "Not available" on the card |
| Follow-up: task banner behind the welcome card | it waits until the welcome is closed |

## Playtest 18

Pictures in `screenshots/playtest18-fixes/`; `before-after-portrait.jpg` is the sweep.

| Finding | Done |
|---|---|
| Enhancing sideways: "Choose a belief" out of sight | what is to be chosen is listed first |
| Victory and defeat screens in the old look, a tab without a name | result and each victory on cards, goals as a checklist; upright the tabs are icons, the chosen one named, so none scrolls (`defeat-tabs-portrait.jpg`) |
| Stats, religion, politics diagram in the old look; green upgrade blobs; "8/⏳" | cards; a religion is shown at once; upgrade button with the unit's name; "+8 per turn" |
| Aircraft list bare text | picture, name, health |
| Rebase targets without names | they were under panels (the rule, targets keep their tile highlight); targets now win over other cities |
| Site card's last line on the frame; "Swap units" cut | more padding; one column upright |

Also fixed: a stack overflow in the badge layout that dropped the 3D map to 2D.

## Playtest 19

Pictures in `screenshots/playtest19-fixes/`.

| Finding | Fix |
|---|---|
| Empire tab stale after a city visit | The Overview builds all its pages anew when it comes back, keeping tab and scroll position |
| Far map flips at a new turn | Not fixed here: cause in `Map3DView.updateFarness`, see below |
| Puppet card: note over the last line | The two "annex first" notes are one; a rule where scrolled text is cut off |
| Building card stays after switching side | Switching Production / City puts the card and the name tag away |
| Enhance religion: open choice scrolled away | The list keeps the first belief still to be chosen in sight |
| Great Artist button overflows | "Golden Age"; any title over two lines gets smaller and ends in dots |
| "Out of range" covers the unit card | The toast is as wide as its text on touch devices and avoids open cards |
| "Extended R…" | A long promotion name gets smaller or a second line |
| Rebase targets not marked | The tile rim was under the city. Target plates get a ring and an aircraft badge |
| Old-looking tables and diagram | Cards for rankings, global status, the diagram and each row of the tables across |

### Far map at a new turn

A new turn builds a new world screen and with it a new `Map3DView`, whose `farness` and `nameChange` start at 0.
They then move by at most 0.2 per frame, although the zoom is already far. A log in the sim showed the new view
going 0.2, 0.4, 0.6, 0.8, 1.0 at an unchanged zoom of 0.33. A fix would be to set both to their targets in the
view's first `updateFarness`.

Carriers that an aircraft can move to still only have the tile rim.

## Playtest 20

Pictures in `screenshots/playtest20-fixes/`.

| Finding | Fix |
|---|---|
| Rebase marks missing far out, weak nearer | Filled cyan frame and larger aircraft badge on plates; the same on the far names (`FarLabels.marked`) |
| Tap on a marked city selects the garrison | It asks "Rebase [unit] to [city]?" with Rebase, Open city and Cancel |
| Enemy city card over turn button and Skip all | The tall place for a card over the minimap ends above the turn cluster |
| Tip cards over Tech/Policies/Diplomacy, one after another | Across, a long tip goes beside the buttons; one tip seen per turn |
| Science card: first line cut at the top | A little room above the first line inside the scrolled text |
| Victory footer a third of the height; chart names overlap | Sideways: headline only, buttons side by side; where names don't fit, own, chosen and leaders keep theirs |
| Welcome card over the settler legend | Upright, a tip goes above a lens legend |
| Black blot on "Choose a promotion" | No icons in the dark text on the brass button |
| Plain promotion screen | Phones: a card for the unit (name, XP, rename) and one for the tree |

## Top bar on two rows (3D world's portrait recording)

The recording had landscape safe insets on a portrait window, which leaves 118 pt less for the bar; with the
portrait insets the four yields fit one row up to 999,999 gold and +99,999 culture. All the same, upright the
figures now get smaller step by step before they take a second row. Picture: `screenshots/topbar-row/`
(left before, right after; above with the recording's insets, below with the right ones and long numbers).

## Playtest 21

Pictures in `screenshots/playtest21-fixes/`.

| Finding | Fix |
|---|---|
| World leader vote cut off | Phones: title card with the outcome, a card per voter, two across sideways |
| Tips over unit, card, Lenses | One place per orientation at the top; a card gives way if the selected unit is under it; the toast moves when a card opens |
| Minimap off also removed Lenses | The lens chips stay |
| Zoom buttons behind the unit card | Touch: above the lens chips and minimap, 44pt, part of the HUD others keep clear of |
| Policy panel, filter, aircraft list, Apollo icon, classic name bar | Wrapped heading; filter heads the list upright; two columns beyond four aircraft; no icons in wrapped lines; name bar above the build list |
| Tap beside the minimap ignored | The resize corner reached 48 units outside what is drawn; now 8 |
| Lenses: legends, menu, two pinks | Legends for Yields and Borders; on phones the menu closes after a choice; the twelfth religion is wine red |
| Damage numbers far from the fight | On the target's flag instead of above it; from afar they no longer climb over stacked city names |

## First run in Apple's iOS simulator

Pictures in `screenshots/mac-run-fixes/`.

| Finding | Fix |
|---|---|
| Main menu upright: version line touches the round buttons | The buttons and the menu stand higher upright |
| 2D map close up: own city plates almost transparent | Plates there faded to 35% once a button or panel covered a sixth of them, which large plates soon do. No fading any more; the panels lie over them |

**Dynamic Island, sideways with "Extend to fullscreen".** Only the world screen draws into the unsafe areas; every
other screen is laid out inside the safe area. On the world screen the bar's content, the buttons, cards, panels,
toasts, tips and the move offers are placed from `safeAreaBoundsInWorld()`. What can lie under the island is the map
and what belongs to it: city plates (which can be tapped, and are reached by moving the map), names, flags, damage numbers.

## Mac simulator playtest

Pictures in `screenshots/mac-playtest-fixes/`.

| Finding | Fix |
|---|---|
| Turned with Options open, the old width stays | On iOS a turn now makes the screen anew, Options is opened again on it; other popups are sized again, and the world screen waits for them |
| Screens without `RecreateOnResize` kept their old layout | Great person, improvement, pantheon, beliefs, vote, vote result and classic tech pickers have it now |
| Tip over "We have encountered..." | The tip waits while the message is up, and then has its full time |
| New game sideways: nation card cut off | Phones: no title there and a smaller face |
| Slider +/- tiny | The 44pt tap area was there; the circle is now twice as wide |

Turned in the sim from sideways to upright with the iOS code path forced on (temporarily): Options, city, tech tree,
policies, overview, diplomacy, new game, load, save, pantheon, beliefs, great person, promotion, improvement,
Civilopedia, victory, espionage, mods, main menu, the world screen alone, with the game menu and with a
great person card. Not turned: the pickers for diplomatic votes and classic techs, multiplayer, map editor.

## Mac simulator pass 3

Pictures in `screenshots/mac-pass3-fixes/`.

- **Options after turning the phone upright** (`options-turned-before.png`, `-after.png`). On iOS every new screen
  announces its visible area. `Popup.onVisibleAreaChanged` then held the frame to 90% of the stage, without the
  allowance `open()` makes for wider content, so the Options pages stuck out of their frame. It now makes the same
  allowance, and popups are refitted whenever a resize changes anything, not only on a turn. The first sim test forced
  the iOS resize path but did not send that announcement, which is why it passed. The turned window is about a header
  row shorter than a freshly opened one; it is centred and nothing is cut.
- **Toast and task banner.** Toasts now keep 10 stage units from the HUD (`tip-gap-after.png`).
- **Load game with no saves** says so, with a Back button, and points to "Show autosaves" when only autosaves exist
  (`load-empty-after.png`, `load-only-autosaves-after.png`).

The iOS behaviour was reproduced by forcing the iOS branches and announcing the visible area in the desktop sim. It has
not been checked on a device or the Mac simulator.

## Phone detection

`PlatformDisplay.isPhoneSized()` switches the compact top bar, compact tile box, notification size and
tile box position. iOS: `userInterfaceIdiom == Phone`. Desktop: only when safe insets are emulated (the sim).
Android keeps the default `false`. iPad and desktop keep the previous top bar and tile box.

## Walked, nothing to fix

Main menu; city screen (landscape); policy, promotion, pantheon and religion pickers; diplomacy (major civ,
city-state, trade); overview (cities, stats, units, politics, religion, wonders, notifications); Civilopedia;
options (other tabs); load and save; victory rankings and charts; world menu; mod manager; map editor.

## Not covered

- Event popups (the game's own ruleset only has the floating tutorial ones) and the "game has been won" popup.
- Spectator overview; multiplayer with real games (the server is not reachable from the sim).
- Other languages than English (out of scope), other UI scales, a real iPad.

## Seen and left

- Unit panel close button renders as a grey dot for some units (unit actions, item 4).
- Keyboard shortcut badges show in the sim (item 8); not checked on iOS.
- "Lenses" is not translated in German (lens-system).
- Victory, nation and espionage lists use small text (theme pass).
- City screen: tile prices are tiny, "Raze city" shows on the capital (item 12).
- Overview, ranking, demographics, map editor and tab headers scroll sideways; that is by design upstream.

## The owner's iPhone 16 Pro as the default

`scripts/ui-sim.sh start landscape|portrait` is now 874x402 / 402x874 pt with insets 62 and home bar 21 / 34.
`start 16` and `start 16-portrait` give the iPhone 16. `scripts/map3d-camera.sh` uses the Pro's size too.

The stage is 600 units on the short side on both phones, so the Pro's layout is 1304x600 units against 1301x600,
and the space inside the insets differs by at most about 3 units. The sweep was run again in both orientations from
a late save (America, turn 282) and nothing needed fixing:

- World: unit, city tapped, tile card with Bombard, battle table, game menu, a toast.
- City screen, technologies, policies, all ten overview pages, victory status (four of its tabs), diplomacy and trade.
- Pickers: promotion, improvement, great person, pantheon, religion, spies. Civilopedia (units).
- Options (About, Display, Gameplay, Automation, Language, Sound, Multiplayer, Advanced), save, load, mods,
  multiplayer, map editor, main menu, both new-game screens.
- Alerts: war declared, tech, golden age, wonder, city conquered, defeat, a demand, the start introduction.

Landscape and portrait of most of these were also compared pair by pair with the iPhone 16 size on the same build.
The battle table, game menu, toast and alerts were only looked at on the Pro. Not walked: victory charts and replay,
first contact and friendship popups (nothing showed in this save), friends list, benchmark screens.
Real safe-area insets on the device have not been read.

## Mac simulator pass 5

Pictures in `screenshots/mac-pass5-fixes/`, `b*`/`pol*` before and `a*` after.

- **Zoom "-" over the "+N" badge** (`zoom-badge.png`). The notification column asked where the zoom buttons were before
  the same update moved them. They are placed first now.
- **A turn dropped the lens and the selection** (`turn-selection.png`, `turn-city-lens-card.png`). The screen made anew
  takes over the selected units or city, the marked tile, the tile card and the lens (`TurnedScreenState`). Not taken
  over: a selected spy, a movement preview, road connecting or swapping in progress.
- **Orientation of a new install.** iOS starts at "Auto", set only when there is no settings file yet
  (`GameSettings.forNewInstall`), so a player who has one keeps what they have, also one who never touched it.
- **Policy confirmation during a turn** (`policy-confirm.png`). The screen is made anew at once and asks again
  (`Popup.reopenOnTurn`). Other popups still stay over the old screen until closed.
- **Battle forecast over Tech, Policies, Diplomacy** (`forecast.png`). Sideways, a forecast that would reach into those
  buttons goes beside them. With more of them (espionage, undo) it moves further towards the middle of the map.
