# Stat icons

Gold, science, happiness and the like as small modelled objects, in place of upstream's flat discs.
Pictures: `screenshots/stat-icons/`. The whole set: `set-dark.png`, `set-light.png`.

Options > Display > UI > **Classic icons** brings the flat ones back, everywhere and at once (`switched-back.jpg`).

## Design language

| Rule | How |
|---|---|
| Things, not signs on discs | Coins, a flask, a lyre, a dove. What tells them apart is the outline first, the colour second, so it also works for those who do not see colours well |
| One material world | Brass, enamel, glass, bone, steel: the brass is that of the panels' frames |
| The known colours stay | Gold yellow, science blue, culture purple, food green, production orange, faith white, population green |
| One light | Warm from the upper left, cool from the lower right, a hard rim from behind |
| One edge | A dark outline of about 1.5 pixels and a soft shadow below, added after rendering and as thick at 44 pixels as at 144. It replaces the disc on bright land |
| Moods are masks of the theatre | One face in five states instead of an emoji |
| Fighting values are steel | Strength, range, movement: grey, as they stand in rows of figures and must not look like yields |

## Which direction, and why

`directions.png` shows three for gold, science, culture and happiness, next to what was there before.

- **A, objects (chosen).** Four different outlines, the most depth, and still told apart at 37 pixels.
- **B, medallions.** The same things as gilded relief on enamel. Handsome when large, but every icon is a circle again: at 37 pixels only the hue is left, and the thing on it is half as big.
- **C, pictograms.** Drawn like the resource markers on the map. The crispest at small sizes, but flat, which is what was to be changed.

## Inventory

Sizes are for an iPhone 16 Pro lying: 1 unit = 0.67 pt = 2.0 px, in both orientations. "Text" is a character in a label (`Fonts`), usually 20 units, about 37 px of picture.

| Icon | Names in the atlas | Shows | Where, and how large |
|---|---|---|---|
| Gold | `StatIcons/Gold`, text | Stack of struck coins | Top bar 36 units = 24 pt = 72 px; city 22-24 units; tiles on the 3D map about 50 px at zoom 1; prices, trade (60 units), overview, notifications, text |
| Science | `Science`, text | Flask of glass and brass | As gold; the ring of the research button; a city that turns production into science (`OtherIcons/ConvertScience`) |
| Culture | `Culture`, text | Lyre with gold strings | As gold; the Borders lens |
| Faith | `Faith`, text | Dove with an olive branch | Second row of the top bar, as gold otherwise; the Religion lens |
| Food | `Food`, text | Apple and an ear of grain | City, tiles, the Yields lens, growth, text |
| Production | `Production`, text | Hammer before a cog | City, tiles, notifications, text |
| Happy | `Happiness`, text | Laughing mask with laurel | Top bar, city, overview, notifications |
| Content, exactly 0 | `Content` (new) | Calm mask | Top bar |
| Unhappy, below 0 | `Malcontent` | Tragic mask, red | Top bar, city, stats overview |
| Very unhappy, below -10, where the rules get harsher | `VeryUnhappy` (new) | The mask cracked and burning | Top bar |
| Golden age | `GoldenAge` (new) | The laughing mask as a sun | Top bar, and next to the progress towards one |
| Population | `Population` | A group; one person when small | City header, notifications, demographics |
| Specialist | `Specialist` | A person with a hat, in greys as it gets tinted | City, worked tiles |
| Trade | `Acquire` | Two arrows around a coin | Trades overview, notifications |
| City connection | `CityConnection` | Links of a chain | City labels on the map, the Trade routes lens |
| Resistance | `Resistance` | Fist | City header and labels |
| Warning | `Warning` (new) | Red sign with a gold rim | Too many units: top bar, overview |
| Strength, ranged, range, movement, interception, religious | `Strength` ... | Shield, bow, target, winged boot, plane, shield with a flame | Unit card, battle, city labels, descriptions: mostly text |
| Turns, death, automation | text only | Hourglass, skull, cogs | "7 turns" everywhere |
| Great people | text only | Palette, cog with dividers, helmet, scales, armillary sphere | Great person points and descriptions |
| Strategic resources | `MapMarkers/<name>` | The seals that mark them on the 3D map, without their post | Second row of the top bar, 36 units |

Upstream has no tourism. Luxuries are not counted in the top bar; the overview keeps the flat resource icons.

## How it works

- `ImageGetter.setNewRuleset` loads the game's own pictures, then `StatArt.install` puts the new ones under the old names, then mods are loaded. So no caller had to change, and a mod's `StatIcons/Gold` wins.
- **Three drawings per icon**: 144, 72 and 44 pixels. The two small ones are modelled anew with fewer and bolder parts (three strings for four, one person for three). `StatArt.SizedDrawable` picks one when it draws, by the pixels it will cover, and lays it exactly on the pixels if it is within 7 % of its own size. That is what keeps the top bar sharp.
- **In text** the icons keep their colours. A label multiplies all it draws by its own colour, which turned the hourglass black on paper; `PaintedBitmapFont` leaves only the transparency to these characters.
- **On land** the 2D map and the city screen drop the dark disc behind them (`StatArt.onLand`).
- The 3D map's yields are in the `MapMarkers` atlas as before ("Art Yield ..."), next to the digits, so its draw calls are the same.

**Texture memory:** one new atlas page, 2048 x 512: 4.0 MB, 5.3 MB with mipmaps. `MapMarkers` stays at its size. The flat icons stay loaded, for the switch.

## Top bar

- Icons 36 units instead of 32. They have no disc, so they need the room for the same weight. Bar height and order are unchanged.
- The colours of the numbers follow the icons. The income stands smaller on the same line as the gold, slightly dimmed; a loss is orange (`bad` in the design system).
- **When a number changes at the end of a turn** it counts for 0.7 s and its icon swells by a quarter (`turn-tick.gif`). This was there before. New: the text is only set when the shown number changes, and the label sits in a group that stops layouts, so the bar is laid out once instead of in every frame.
- Figures: the display font's lining figures have different widths ("1" is narrower), so a counting number moves a little within its place. The body font's are all alike.

## Making them again

```bash
pip install bpy pillow numpy scipy
python3 tools/staticons/build.py                                  # all, about five minutes on 4 cores
python3 tools/staticons/build.py --only Gold,Food                 # some
python3 tools/staticons/build.py --only Gold --preview /tmp/a.png # a sheet to judge by; writes nothing into the game
python3 tools/staticons/build.py --reuse                          # only the finish, from renders in build/staticons
python3 tools/staticons/directions.py                             # the three directions; needs node with playwright
python3 tools/staticons/sheet.py                                  # the sheets of the whole set
```

`icons.py` has one function per icon, `kit.py` the shapes, materials and lights, `build.py` the finish. Then start the desktop app once, which packs the atlas.
A new icon in `StatArt/` appears as `StatIcons/<name>`. `StatArtTest` checks that every icon has its sizes.

## Second round: signs, actions, land

The other flat icons that are seen all the time, in the same manner. All: `signs.png`. Before and after: `actions-and-notifications.jpg`, `worker-and-notifications.jpg`, `improvements.jpg`, `resources.jpg`, `wonder-card.jpg`; upright: `portrait-second-round.jpg`.

Ranked by how often they are on the screen:

| Rank | Group | On the phone | Done |
|---|---|---|---|
| 1 | Unit actions: Promote, Explore, Sleep, Skip, Fortify, Heal, Build, Found city, More, ... | Action bar, 34 units = 68 px; the "More" sheet, 20 units | 37 of 38, not the arrow that closes a page. Some share a model: Guard is the shield, Swap the two arrows, Transform the green arrow |
| 1 | Notifications at the right edge, and what the turn button asks for | About 60 px on a teal disc. Several were black there, and hardly to be seen | War, diplomacy, death, crosshair, city-state, city, quest, question, spy, ruins, barbarians, promotion. Units, nations and technologies keep their own icons |
| 1 | Shortcut row: policies, diplomacy, lenses, espionage, undo; Map | 60 px | Yes. The research button shows the technology's icon |
| 2 | Resources | Overview, trade, city, text, 2D map | The seals of the 3D map (tools/markers3d), so one resource looks the same everywhere. No new texture |
| 3 | Improvements | List of the worker, technologies, encyclopedia, text | All |
| 3 | Emblems on cards | 96 to 128 units | Natural wonders: a landscape. World wonders: their drawing on a brass medal instead of a white disc |
| 4 | Overview tabs, diplomacy | 30 units | Where one of the above fits |
| - | **Not done:** buildings and wonders (some 150), units, technologies, promotions, policies, beliefs, the remaining white signs of menus | | Next in line would be buildings, then promotions |

- `StatArt.signs` says which model stands for which flat icon. These are black or white and get tinted by their callers, so they are not exchanged under their names: `StatArt.painted(path)` gives the new one, `paintedOr(path, color)` that or the tinted flat one. `Portrait` finds them by itself and leaves out its disc.
- If a mod replaces a flat icon, the new one steps back (`StatArt.yieldToMods`).
- Heal shows a heart: a red cross on white is a protected sign.
- Sizes: 72 and 44 pixels; 144 too for what is on cards; 88 and 44 for improvements. One page of 2048 x 512, **4.0 MB, 5.3 MB with mipmaps**. With the first round that is 8 MB, 10.7 MB with mipmaps.
- `signs.py` has the models.

**Also in this round:** at top bar size the coins are now three thick ones with a dark gap and a wide rim, and the mask has larger eyes and no folds (`topbar-second-round.png`). Icons in text were checked again on the card of a natural wonder (`natural-wonder-card.jpg`): all text gets them from one place, `Fonts.allSymbols`.

## What is weak, and open

- **Very small:** on the map, zoomed out, production is the busiest: cog and hammer run into each other below some 30 pixels. The bow is thin in text.
- **Plastic:** enamel and skin shine alike, so the masks and the apple look a little like toys when enlarged. Wear, engraving or a painted texture would help the 144 pixel versions.
- **People** have no faces and look like pieces of a board game, next to masks that do.
- **Not redone:** see the last line of the table above. The small signs on unit flags stay flat on purpose: they are tinted and about 20 pixels wide.
- **Terrace farm** looks a little like a cake, and the quill of the policies is plain when small.
- **A count can be missed:** when a reward moment covers the screen, the numbers count behind it. Holding them back would keep the phone drawing while it waits for a tap.
- The 2D map was checked too (`2d-map-and-tile-card.jpg`); tablets and a mod with icons of its own were not.
- Seen only in the desktop simulator at the phone's pixel density, not on a phone.
