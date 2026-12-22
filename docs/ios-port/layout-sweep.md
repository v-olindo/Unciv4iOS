# Layout sweep: audit items 3, 6 and 7

Checked in `scripts/ui-sim.sh` (iPhone 16: 852x393 pt landscape with 59/59/21 insets, portrait 393x852 with 59/34),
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
| World: notifications (phones) | About 9 pt text | Larger scale and padding (rows are still under 44 pt) | `hud-after.png` |
| World: battle preview | Covered the unit panel's next arrow | Shifted right when there is room; tile box hidden meanwhile | `battle-before.png` / `battle-after.png` |
| Victory status (two tabs) | Fifth column and texts ran off screen | Column texts wrap; portrait scrolls with readable columns | `victory-before.png` / `victory-after.png` |
| Options: Multiplayer tab | Dropdowns and "Check connection" cut | Phone popup uses the width iOS already gives it after layout | `options-mp-before.png` / `options-mp-after.png` |
| Overview: Notifications | Turn selector pushed off the right edge as entries loaded | Re-anchored after resizing | none |
| Multiplayer | Subtitle truncated | Wraps | `multiplayer-before.png` / `multiplayer-after.png` |
| City screen, portrait | City name cut to "Per..." | Name may use more width | `city-portrait-before.png` / `city-portrait-after.png` |

## Phone detection

`PlatformDisplay.isPhoneSized()` switches the compact top bar, compact tile box, notification size and
tile box position. iOS: `userInterfaceIdiom == Phone`. Desktop: only when safe insets are emulated (the sim).
Android keeps the default `false`. iPad and desktop keep the previous top bar and tile box.

## Walked, nothing to fix

Main menu; city screen (landscape); policy, promotion, pantheon and religion pickers; diplomacy (major civ,
city-state, trade); overview (cities, stats, units, politics, religion, wonders, notifications); Civilopedia;
options (other tabs); load and save; victory rankings and charts; world menu; mod manager; map editor.

## Not covered

- Overview Trades and Resources tabs (greyed out in the test game).
- Trade offer popup, war/wonder/era popups other than tech and city-state meeting (popups belong to `ui-quick-wins`).
- Great person picker, diplomatic vote, espionage, spectator, replay, demographics, language picker.
- Mod details, map editor load/save tabs, multiplayer friends and add-game screens.
- Portrait: only new game, world, city, tech tree, overview cities, victory, load.
- Languages other than English; other UI scales; a real iPad.

## Seen and left

- Unit panel close button renders as a grey dot for some units (unit actions, item 4).
- Keyboard shortcut badges show in the sim (item 8); not checked on iOS.
- Dropdown list rows are about 11 pt tall (skin style, affects every select box).
- Expanded section headers, victory/nation lists and tech tree nodes use small text (theme pass).
- City screen: tile prices are tiny, "Raze city" shows on the capital (item 12).
- Overview, ranking, map editor and tab headers scroll sideways; that is by design upstream.
- "Last refreshed ..." on the multiplayer screen is still truncated.
