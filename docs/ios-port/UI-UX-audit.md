# UI/UX audit: what keeps Unciv4iOS from feeling like "real Civ"

Each item carries its status; the findings themselves are as they were seen when written.

Written 2026-12-20, from:
- a playthrough of the first turns in the iPhone-shaped desktop sim (`scripts/ui-sim.sh`, iPhone 16 landscape, safe insets on);
- a web survey of the Civ V, VI and VII interfaces, including the iPhone and iPad versions;
- a survey of the 1,313 GitHub repos tagged `unciv-mod`.

Each item is tagged with where the evidence came from:
- **[seen]**: observed in the sim.
- **[code]**: checked in the source.
- **[civ]**: what the Civ games do, with sources at the end.
- **[mods]**: what mod popularity suggests.
- **[unverified]**: plausible but not confirmed.

Items are ordered by impact within each tier. Tier 1 makes the game feel unfinished on a phone. Tier 2 is missing Civ conventions. Tier 3 is art direction and "feel".

---

## Tier 1: mobile fundamentals

1. **Modal popups interrupt constantly. [seen]**
   - **Status: DONE** – routine events are toasts, milestones are moment cards. [Reward-moments.md](Reward-moments.md), `RoutineAlerts`.
   - Meeting two city-states on turn 2 produced two back-to-back full-screen "We have encountered…" popups, each with an "Excellent!" button. The same events were also listed in the notification column.
   - The game intro is a wall of lore text with no leader image.
   - Players complain about the same thing in Civ ("the whole game stops til I click okay"). [civ]
   - *Fix:* routine events become non-blocking toasts or notification entries. Keep modals for real decisions only (war declarations, trade offers, wonders, era changes), and batch them.
   - *Later (leader faces):* the destruction of a major civilization is a popup again, with the leader's last words and defeated face; it had become a toast, and the defeated leader was never seen. City-states still go with a toast. `RoutineAlerts.isRoutine`.

2. **The tutorial banner blocks the top-centre of the map and never goes away. [seen]**
   - **Status: DONE** – the banner goes away when the step is done, collapses to a chip, and says "tap". [layout-sweep.md](layout-sweep.md).
   - "Move a unit!" stayed up after the warrior was moved, and was still there after several turns.
   - It says "Click on a unit → Click on a destination…" on a touch device.
   - *Fix:* dismiss it when the step is done, make it collapsible, and use touch wording ("tap") on mobile.

3. **HUD panels overlap and fight for space. [seen]**
   - **Status: DONE** – HUD panels, cards and messages keep off each other. [layout-sweep.md](layout-sweep.md) (playtests 8 and 9, audit leftovers).
   - The notification column on the right runs under the tile-info box.
   - The tile-info box is always visible and is a raw text list ("Grassland / Jungle / Settler - Arabia / +25% to unit defence / Fresh water").
   - A stray empty white square appeared where that box had been.
   - *Fix:* one layout for the right edge, with tile info shown on demand (tap or long-press a tile) instead of always.

4. **Unit actions are a column of text pills, and dangerous ones sit beside routine ones. [seen]**
   - **Status: DONE** – icon action bar, destructive actions behind "More" with a question. [Turn-flow.md](Turn-flow.md).
   - "Disband unit" (skull icon) sits right under "Automate", one tap away and no bigger or smaller.
   - "Found city (💀)" shows a skull with no explanation.
   - The unit panel's close button rendered as a grey dot for the settler.
   - *Fix:* an icon action bar (Civ VI style) with long-press labels. Destructive actions go behind "More", with a confirmation.

5. **Stacked units are hard to select. [seen]**
   - **Status: DONE** – tapping the tile again cycles through what is on it (`UnitTable.tileSelected`).
   - Tapping the tile holding the settler and the warrior kept selecting the warrior. The only way to reach the settler was the arrows in the unit panel.
   - *Fix:* tapping again cycles through the stack, or a small stack picker appears.

6. **Text is clipped or overflows. [seen]**
   - **Status: DONE** – for English, the only language in scope. [layout-sweep.md](layout-sweep.md).
   - The civ picker's "Personality:" line is cut to "ality: Hedonistic…".
   - New-game dropdowns are cut off by their column ("Generated", "Rectangular").
   - The tech description spills over the bottom bar's divider.
   - The tech tree's era header is clipped at the top.
   - *Fix:* a clipping sweep across all screens at the iPhone aspect ratio. The sim makes this cheap to repeat.

7. **Small, dense type in the top bar. [seen]**
   - **Status: DONE** – compact top bar with larger numbers on phones; year, era, faith and golden age on demand. [layout-sweep.md](layout-sweep.md).
   - Yield icons are tiny, with superscript `+4` / `±0`. Era and strategic resources are not shown.
   - Small type was the main complaint about Civ VI on iPhone, more than the controls (Macworld, AppleInsider). [civ]
   - *Fix:* larger numerals, fewer always-visible stats, tap to expand.

8. **Keyboard-shortcut badges ("N", "F6") appear on buttons. [seen]**
   - **Status: DONE** – no key badges on touch devices (`GUI.isTouchPlatform`); the sim behaves the same.
   - They are useless on a phone.
   - [unverified] whether the iOS build hides them. Check on the Mac simulator.

## Tier 2: information and flow (Civ conventions)

9. **Turn prompts are scattered.** Unciv already has a Civ VI-style blocker ("Next unit / Pick construction / Pick a tech / Next turn"), but it is spread across the screen. [seen]
   - **Status: DONE** – one turn button with badges. [Turn-flow.md](Turn-flow.md).
   - "Pick a tech!" is top-left.
   - "Pick construction" and "Next unit" share the top-right slot.
   - A separate "Cycle" button sits next to them.
   - Civ VI puts all of this in one bottom-right button that jumps to whatever needs attention, and it always offers a way to cycle or force the turn to end. [civ]
   - *Fix:* one primary action button, plus small badges.

10. **Settler lens: shade tiles good / OK / bad for a new city, and explain why. (Your request, from Civ VII.)**
   - **Status: DONE** – settler lens with reasons. [Lenses.md](Lenses.md).
    - The scoring already exists. [code] `CityLocationTileRanker` scores candidate tiles for the AI.
    - The display is minimal. `WorldMapTileUpdater` (the "Z-Layer 7" block) only puts a marker on the **top 3** tiles that score at least 50, within 5 tiles of the settler. The option is "Show suggested city locations…" in Display settings.
    - *Proposal:*
      - Tint every explored, reachable tile in range by score band (green / yellow / red). Grey out tiles where founding is illegal ("too close to a city").
      - Tap a tile to see why: fresh water, coast, new luxuries, strategic resources, food and production in range, overlap with existing cities, distance penalty.
      - Turn the lens on automatically when a settler is selected.
    - *Caveat from Civ VII feedback:* players said its settler lens "masks the map too much". [civ] Keep the tint light and add a toggle.

11. **General lens system.** The five green icons stacked above the minimap are map-overlay toggles, but they have no labels. [seen]
   - **Status: DONE** – labelled lens chips. [Lenses.md](Lenses.md).
    - *Fix:* a labelled lens chip bar: Settler, Resources, Yields, Borders/Culture, Religion, Trade/Routes.
    - Lenses are the most-modded part of the Civ VI UI ("More Lenses", CQUI). [civ]

12. **City screen. [seen]**
   - **Status: DONE** – [City-screen.md](City-screen.md).
    - **Done:** see `City-screen.md`.
    - A large "Raze city" button sits top-centre on your own capital.
    - Picking a build takes two steps: tap the row, then tap "+". Tapping the row only highlights it.
    - Tile-purchase prices are tiny red "34"s on the hexes.
    - Panels stack and shift as sections expand.
    - Palace is listed under a "Wonders" heading.
    - *Fix:* follow Civ VI and CQUI:
      - a side panel over the live map;
      - one tap to queue;
      - readable purchase costs;
      - a "next border tile in N turns" marker;
      - Civ VII-style previews of a building's effect before you commit. [civ]

13. **Tech tree.** The structure is fine: era bands, unlock icons, turn counts. [seen]
   - **Status: DONE** – [Tech-tree.md](Tech-tree.md); the finished tech is a moment card ([Reward-moments.md](Reward-moments.md)).
    - Choosing a tech takes two steps: tap the node, then "Research".
    - Descriptions only appear in a cramped bottom strip.
    - Finishing a tech has no reward moment. Civ VI's narrated quotes were widely praised. [civ]

14. **Diplomacy. [seen]**
   - **Status: DONE** – [Diplomacy.md](Diplomacy.md).
    - **Done:** see `Diplomacy.md`.
    - The HUD button is an unlabelled speech-bubble icon.
    - The screen opens with an empty right-hand pane until you pick someone.
    - Leaders are represented by nation icons; there are no portraits. [code] None of the 34 leaders has portrait art in the repo, although Unciv does support portraits from mods.
    - In Civ, the leader screen is the emotional centre of the game. [civ]

15. **Overview screen. [seen]**
   - **Status: DONE** – phones have an empire summary and captioned, sortable tables with fixed headers on every list tab. [layout-sweep.md](layout-sweep.md).
    - A spreadsheet whose column headers are unlabelled icons (person, apple, gear, shield, castle, hand…).
    - *Fix:* labels or header tooltips, and per-city drill-down.

16. **No tile inspection gesture. [seen]**
   - **Status: DONE** – long press shows the tile. [Lenses.md](Lenses.md).
    - Tapping a tile updates the always-on text box.
    - *Fix:* long-press for a yield breakdown, with Civilopedia links. "Can't hover a tile to see what it gives" was PC Gamer's top Civ VI complaint. [civ]

## Tier 3: art direction and feel

17. **Unexplored map is a flat navy void. [seen]**
   - **Status: DONE** – unexplored land is parchment. [3D-architecture.md](3D-architecture.md), [Design-system.md](Design-system.md).
    - The same navy fills the safe-area letterbox around the main menu and the whole background.
    - Civ VI draws explored-but-unseen land as a parchment map, and Civ V's Strategic View shows a 2D board-game look reads well. [civ]
    - *Fix:* a parchment texture or shader for fog and unexplored areas. Cheap, and it changes the first impression more than anything else on this list.

18. **There is no visual identity.**
   - **Status: DONE** – the Cartographer theme. [Design-system.md](Design-system.md).
    - Every panel is the same navy rounded rectangle. The only skin shipped is "Minimal". [code]
    - The skin system can re-colour and re-texture boxes, but it cannot change fonts or layout. That explains why there are almost no skin mods (2–3 repos, 0–8 stars each). [mods]
    - *Fix:* a designed theme (framed panels, parchment and bronze, a display serif for headings). This needs code, not just a skin JSON.

19. **Main menu. [seen]**
   - **Status: DONE** – title art and themed buttons, edge to edge; a picture of the 3D world when 3D is on. [Design-system.md](Design-system.md), [layout-sweep.md](layout-sweep.md).
    - No logo or title art.
    - Generic buttons in two offset columns over a live map.
    - Navy bars in the safe areas.

20. **New-game flow. [seen]**
   - **Status: DONE** – quick setup with civilization cards on phones. [layout-sweep.md](layout-sweep.md).
    - A dense three-column form.
    - The civ picker is a list of flat coloured bars with emblems, with no leader art and no "pick a civ" moment.
    - *Fix:* a card or carousel picker with leader art, the unique ability and the unique unit, plus a "quick start with defaults" path.

21. **Juice: animation and audio.**
   - **Status: DONE** – [Game-feel.md](Game-feel.md), [Reward-moments.md](Reward-moments.md), [Sound-sources.md](Sound-sources.md).
    - [unverified] Unit moves looked instant in the screenshots, but I didn't film it.
    - No fanfare for founding a city, no wonder splash, no era-change moment. [seen]
    - Sound effects ship in `android/assets/sounds`, including era city ambience. Music does not ship: `MusicController` offers to download one track from incompetech.com. [code]
    - Audio mods are titled things like "Kiss the silence goodbye" and "Bored of the annoying unciv base music?". [mods]

22. **Terrain and unit art.** The default is the HexaRealm tileset with AbsoluteUnits sprites. [code]
   - **Status: DONE** – the 3D world replaced the "2.5D" recommendation below. [3D-architecture.md](3D-architecture.md).
    - The most-starred Unciv mod is the 5Hex tileset (156★). Graphics mods are only about 5–12% of all mods but get a large share of stars. [mods]
    - See the licensing notes below before bundling any of them.
    - **Chosen direction (2026-12-21): seamless, blended terrain in the style of 5Hex.**
      - The owner disliked the hard hex outlines of the default art, and liked how 5Hex flows across tiles.
      - The same save was rendered in four tilesets in the sim to compare: HexaRealm (default), 5Hex, UnTile and HexaMirabilis.
      - HexaMirabilis rendered broken on this version.
      - 5Hex's licence is CC BY-NC-SA. That allows a free build with credit and changes shared under the same licence, but not a paid build. A paid build needs original art in this style, or the author's permission.
      - The hex grid can still appear on demand, while moving units or with a lens on, without being part of the base look.

23. **Ambient tile animation: sheep grazing, trees swaying, water shimmering.** (Owner request.)
   - **Status: DONE** – on the 3D map (waves, trees, people, smoke), capped, stopped when idle, behind popups and in iOS Low Power Mode, with a switch. The 2D map stays still. [3D-architecture.md](3D-architecture.md), [City-life.md](City-life.md).
    - The terrain is completely static today. [code]
      - `TileGroup.act()` is empty, and the tile layers only run `act()` when flagged `actable`.
      - Rendering is on-demand by default (`continuousRendering = false`), so the screen only redraws on input. That saves battery.
    - *Approach, cheapest first:*
      1. **Animate visible tiles only, from a single ambient layer.** Animating every tile on the map would cost too much.
      2. **Procedural motion using existing sprites.** No new art needed:
         - A water shimmer and drifting cloud shadows (a shader or an overlay).
         - Gentle sway for forest and jungle sprites.
         - Small wander and bob tweens for animal resources.
         - 5Hex's `Sheep.png` (120×105) is three separate sheep on a transparent background, so it can be split into individual sprites that each wander.
      3. **Frame-by-frame animations** for hero items (wonders, city smoke, wildlife). This needs new art.
    - *Battery on iPhone:* ambient motion needs redraws.
      - Cap them at about 20–30 fps on the world screen only.
      - Pause during modals, when idle for a while, and in Low Power Mode.
      - Keep an off switch.
    - *Licence:* reworked 5Hex sprites stay CC BY-NC-SA.

---

## What the mod scene says

Counted from GitHub topics. The search API caps results at 1,000, so star totals cover the top 1,000 repos.

| Category | Repos | Stars |
|---|---|---|
| Expansions | 293 | 1,144 |
| Fun | 201 | 749 |
| Mods of mods | 100 | 213 |
| Rulesets | 93 | 1,210 |
| Graphics | 63 (about 165 by keyword) | 554 |
| Audio | 32 | 144 |
| Maps | 26 | 202 |

- **Most mods are content.** About half add civs or nations. Many are faithful recreations: Civ V Brave New World (two separate mods), LekMOD as "RekMOD" (152★), Civ VI (90★, plus companion icon and tile sets), and Civ IV. So players want more Civ-faithful content and mechanics.
- **The visual mods target exactly the gaps above:**
  - Richer terrain: 5Hex, UnTile (Civ VI strategic look), HexaMirabilis, Pix5.
  - Detailed unit sprites: AbsoluteUnits/XL.
  - Civ iconography and leader portraits on the diplomacy screen.
  - Wonder, era and victory splash screens.
  - Readable borders: Thin Bubbly Borders.
  - Colour-blind icons.
- **Audio is the smallest category but the clearest complaint.** The base game is close to silent.
- **UI skins barely exist.** That is because the skin system can't restructure layout, not because people like the UI.

**Licensing, if we want to bundle art** (from each repo's LICENSE file or README):

| Status | Mods |
|---|---|
| OK with attribution | AbsoluteUnits/XL (CC-BY-4.0, already in base Unciv); UnTile Civ6 tileset (MIT); HexaMirabilis (MIT); RealTiles (MIT); Thin Bubbly Borders (CC-BY-4.0, stated in README) |
| Restricted | 5Hex (CC BY-NC-SA 4.0): non-commercial and share-alike, so **never in a paid App Store build** |
| Not usable | Civ V leader portraits, Civ 5/6 icon packs, Civ music packs, voices, era screens: Firaxis assets, and the READMEs say so |

## Should we go 3D? Recommendation: no, go "2.5D"

This is engineering judgement from the code and the art inventory.


**Why not 3D:**

- **Renderer:** the map is a Scene2D tree of 2D layered tile groups (`TileGroup` layers: terrain, features, improvements, units, overlays, city buttons). Going 3D means rewriting the map renderer, camera and touch picking, and keeping a 2D path for mods.
- **Art volume:** the Gods & Kings ruleset alone has about 127 units, 124 buildings, 36 terrains and features, 37 resources, 35 improvements and 34 leaders. In 3D, every unit needs a modelled, textured, rigged and animated version, and every leader needs an animated scene to match Civ.
  - I can write the rendering code. I can't produce hundreds of consistent, production-quality 3D models.
  - [unverified] whether today's AI 3D generators reach that quality and consistency. I haven't tested them here.
- **Mod compatibility:** 1,300+ mods are built on 2D sprites, and 3D would orphan all of their art.
- **Device cost:** iPhone performance, battery and heat for a game players run for hours.

**What gets most of the "real Civ" feel in 2D:**

- A parchment fog of war.
- Tile edges that blend into each other, plus animated water and clouds (a shader).
- Light vignette and colour grading.
- Unit move, attack and idle tweens.
- A designed UI theme.
- Leader portraits.
- Reward moments: founding a city, a tech quote, wonder and era splashes.
- Music.

Civ V's Strategic View and Civ VI's parchment map show that a flat look can read as Civ. This is a fraction of the 3D effort and keeps mods working. If we want depth later, a pseudo-3D tilt on the map camera is a contained experiment, not a rewrite.

## Suggested order

1. **Quick wins (days):**
   - Stop routine modals.
   - Fix the tutorial banner.
   - Sweep clipping and overlap.
   - Move destructive actions behind "More".
   - Tap-to-cycle stacked units.
2. **Settler lens with explanations.** The scoring engine already exists.
3. **Lens chip bar, plus long-press tile inspection.**
4. **Parchment fog and a theme pass:** panels, fonts, main menu.
5. **One primary turn-action button.**
6. **City screen redesign.**
7. **Reward moments and music,** using only royalty-free or commissioned audio.
8. **Leader portraits and the diplomacy screen.** Needs original or commissioned art.

---

## Sources (Civ research)

Most pages could not be fetched from this environment, because they are outside its network allowlist. The claims marked [civ] come from search snippets of these pages:

- Civ VI turn-blocker button: https://forums.civfanatics.com/threads/stuck-on-unit-needs-orders.604642 , https://www.gamepressure.com/sidmeierscivilization6/interface/ze92ba
- Civ VI lenses: https://www.civilopedia.net/standard-rules/concepts/world_7 , https://forums.civfanatics.com/threads/more-lenses-now-compatible-with-gathering-storm.606150/
- Civ VII settler-lens complaint and UI wishlist: https://forums.civfanatics.com/threads/my-immediate-ui-wishlist.694771/page-6
- Civ VII UI backlash and patches: https://www.pcgamer.com/games/strategy/as-civilization-7-languishes-with-a-mixed-rating-on-steam-developers-say-theyre-looking-into-feedback-about-its-wildly-unpopular-ui , https://civilization.2k.com/civ-vii/game-update-notes/2025-mar-25-patch-1-1-1/
- Civ VII production preview: https://civilization.2k.com/civ-vii/from-the-devs/developing-settlements/
- CQUI (Civ VI UI mod): https://github.com/civfanatics/CQUI_Community-Edition
- Civ VI parchment art direction: https://wccftech.com/civilization-vi-interview-with-sarah-darney-and-brian-busatti/amp/
- Civ V Strategic View: https://kotaku.com/400-turns-of-civilization-v-5602257
- Civ VI on iPhone (legibility): https://www.macworld.com/article/3310235/gaming/civilization-vi-iphone-review.html , https://appleinsider.com/articles/18/10/04/hands-on-civilization-vi-in-its-entirety-has-made-its-way-to-the-iphone
- Civ VII on iPhone (Apple Arcade, Feb 2026): https://appleinsider.com/articles/26/02/05/apple-arcades-civilization-vii-is-good-but-falls-short-of-greatness
- Tile-inspection complaint: https://www.pcgamer.com/14-tiny-things-that-drive-me-crazy-about-civ-6
- Popup and notification complaints: https://forums.civfanatics.com/threads/notification-banners-covering-the-screen.602603
- Community poll (information beats looks): https://forums.civfanatics.com/threads/lets-talk-ui.619729
