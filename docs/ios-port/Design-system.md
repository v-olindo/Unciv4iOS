# Design system: "Cartographer"

The game is a map on a cartographer's desk. The desk is ink-green leather with brass fittings: that is where controls live.
Anything the world tells you (unexplored land, messages, the title) is ink on paper.

This rule decides every new element: **a control or a readout is a dark panel with a brass frame; news and geography are paper.**
Dark panels stay dark also because hundreds of upstream labels and icons are white.

Screenshots: `screenshots/theme/`. All components on one sheet: `screenshots/theme/components.png`.

## Colours

Source: `TOKENS` in `tools/theme/build_skin.py`, which writes them to `jsons/Skins/Cartographer.json`. In code: `skinStrings.getNamedColor("brass-200", fallback)`.

| Token | Hex | Use |
|---|---|---|
| ink-950 / 900 / 850 / 800 / 700 | 0C1618 / 12211F / 14262A / 1A3034 / 234145 | outlines / screen ground / panel bottom / quiet panels / panel top |
| teal-600 / 500 / 300 | 27555A / 32706F / 8ACDC2 | buttons / selection / links |
| brass-200 / 400 / 600 / 800 | F1DBA4 / D6AE62 / 9C7438 / 4A3517 | headings / highlights / frames and lines / adopted, done |
| oxblood-500 / 700 | 973432 / 64201F | irreversible actions only |
| paper-100 / 200 / 400 | F2E6C8 / E4D0A3 / BFA26C | messages, cards |
| text, text-muted | F7F0DE, B9C2B8 | on ink |
| text-on-paper, text-on-brass | 2B2013, 241806 | on light |
| good / bad | 7FD0C0 / F49A6C | on ink. Blue-green against orange, so not red against green |
| good-on-paper / bad-on-paper | 17605A / 983414 | on paper |

`build_skin.py` fails if one of its listed text pairs drops below 4.5:1 (WCAG AA). It cannot see colours set elsewhere in the code.

Generic `Color.WHITE`, `RED` and `GREEN` passed to `toLabel` become text, bad and good. A colour that means something of its own (nation, yield) stays as it is.

## Type

| Role | Font | Sizes (stage units) |
|---|---|---|
| Headings, large numerals, main buttons | Alegreya Bold, as "Unciv Chart Display", lining figures | 24 and up, automatically |
| Everything else | Source Sans 3 Medium, as "Unciv Chart Text" | 14 captions, 18 body, 20 emphasis |

- Both are OFL and cover Latin, Greek, Cyrillic and Vietnamese. Other scripts come from the system's fonts, character by character, as before.
- Every platform draws glyphs itself and `Fonts` packs them into textures at size 100. `FontImplementation.createFromAsset` adds "draw from this file" on desktop (AWT), iOS (CoreText) and Android (Typeface).
- A font chosen in the options replaces both.
- `tools/theme/build_fonts.py` gives both fonts the same line metrics and an apparent size close to the system fonts the layouts were made for.
- 1 unit is about 0.62 pt on an iPhone in landscape. 14 is the smallest size to use.

## Components

| Component | Skin path or call | Image |
|---|---|---|
| Panel: scooped corners, brass rule, hairline | `WorldScreen/UnitTable`, ... | Panel |
| Large panel: popups, cards with choices | `General/Popup/InnerTable`, `General/TutorialCard` | PanelLarge |
| Quiet panel: passive readouts | `WorldScreen/TileInfoTable`, `General/List` | PanelQuiet |
| Bars: brass rule on the inner edge | `WorldScreen/TopBar/StatsTable`, `General/PickerPane/BottomTable` | BarTop, BarBottom |
| Secondary button (default) | `toTextButton()` | Button |
| Primary button, at most one per screen | `ThemeStyles.setPrimary(button)` or style "positive" | ButtonPrimary |
| Destructive button | style "negative" | ButtonNegative |
| Turn button | `WorldScreen/NextTurn/Button` | ButtonMain |
| Tab | `ThemeStyles.setSelected(button, ...)` | ButtonSelected, ButtonQuiet |
| Lens chip | `WorldScreen/Minimap/LensChip`, `...Active` | Chip, ChipActive |
| Notification | `WorldScreen/Notification` | Paper |
| Toast, tooltip | `WorldScreen/AlertToast`, `General/ToastPopup`, `General/Tooltip` | PaperCard |
| List row, section header | `CivilopediaScreen/EntryButton`, `General/ExpanderTab` | Row, RowSelected, Header |
| Select box, checkbox, text field, slider | set in `ThemeStyles` | select-box, checkbox, Field |

Elements without their own image fall back to the grey basic shapes and get tinted, for example nation colours.

**Icons:** one colour on ink (heading colour next to headings, else text). On paper or brass use the dark text colour. Yield, resource and nation icons keep their own colours;
use `ColorMarkupLabel` or `TrueIconTextButton` where a dark text colour would tint inline icons.

The yields and stats are modelled objects with an outline of their own: no disc behind them, no tint. See [Stat-icons.md](Stat-icons.md).

**Spacing:** 4, 8, 12, 16, 24. Panel padding 8, large panels 10 plus the popup's own 20, 16 from screen edges.

**Touch:** 44 pt = 72 units in landscape. The main menu and compact top bar meet this. Ordinary text buttons (about 50 units) and list rows do not; growing them is a layout change per screen.

**Motion:** 0.15 s for state changes, 0.3 s for things that enter or leave, 1.6 s only for the menu's map. Ease out (`Interpolation.pow3Out`); nothing loops.
Only the menu's map uses this so far; the toast fade (0.4 s) and other upstream animations are unchanged.

## Backgrounds

- `ThemeBackdrop` tiles the desk behind every screen over the whole window, so the areas around the notch and home bar belong to the picture. Popups darken them too.
- `PaperVeil` + `MapVeilLayer` draw the 2D fog of war: one quad over the map. A small mask texture (one texel per 13 units, updated only when something changes) says what is known and in view.
  Unknown land is the same parchment as in the 3D map, with a ragged inked edge; land not in view turns into a sepia drawing. If the shader does not compile, the per-tile fog returns.
- The main menu uses the same veil with an island-shaped mask (`MenuChart`).

## For skins and mods

"Minimal" is still there under Options > Display > UI Skin and brings back the old look, except for the new menu layout. A mod skin can define everything above: `imageScale`, `textFont`,
`displayFont`, `backdrop`, `mapPaper`, `colors` and the new paths; see `docs/Modders/Creating-a-UI-skin.md`. A mod may also ship its own `Cartographer.json` to change single elements.

## Rebuilding

```bash
pip install pillow numpy fonttools
python3 tools/theme/build_skin.py       # nine-patches and config; the atlas is repacked when the desktop app starts
python3 tools/theme/build_textures.py   # paper, desk, compass, title
python3 tools/theme/build_fonts.py <SourceSans3-Medium.ttf> <Alegreya-Bold.ttf>
python3 tools/theme/preview.py out.png  # component sheet
```
