# Diplomacy

Audit item 14. Look and tokens: `Design-system.md`. Screenshots: `screenshots/diplomacy/`.

**Idea:** you stand before someone. Their half of the screen is paper: their portrait, their
name, their words, and how they feel about you. Your half is the desk: what you know and what you can do.

## Landscape (phone: 1184 x 600 units, 1 unit = 0.62 pt)

```
+-----+-----------------------+---------------------------------------+
| (o) |  parchment            | Relations                          X  |
| (o) |      ( coin with )    | + We have shared embassies        +5  |
| (o) |      (  figure   )    | - You have denounced us!         -35  |
| (o) |   Nebuchadnezzar II   | Treaties    Open borders     12 turns |
| (o) |   "What do YOU want?" | At war with (o) (o)   They want  [ ]  |
| ... |  [--------|--*-----]  |---------------------------------------|
|     |  Enemy   -47          | [Trade] [Friendship] [Demands]        |
|     |                       | [Denounce] [Declare war] [On the map] |
+-----+-----------------------+---------------------------------------+
  who     the scene: paper      the desk: facts, then one list of actions
```

## Portrait (600 x 1159 units)

```
+--------------------------------+
| (o) (o) (o) (o) (o) ...        |
| ( coin ) Nebuchadnezzar II     |
| (      ) "What do YOU want?"   |
| [-------|--*------] Enemy -47  |
| Relations                    X |
| facts, scrolling               |
| actions, two columns           |
+--------------------------------+
```

## Trade

```
| < Trade                               |
| You                | Babylon          |
|  Silk        x     |  60 gold     x   |   on the table: tap to take back
|  ---- available ---|--- available --- |
|  Gold  340   +     |  Iron  2     +   |   tap to add
| [ they would refuse |====----| ] [ Offer ] |
```

- The scale at the bottom uses the same evaluation the computer player will use on its turn. It is hidden for human players.
- Offers are still answered on their turn, as before.

## City-states

The figure is a painting of the city, one for each type. The scale is influence, with marks at 30 (friend), 60 (ally) and the ally's own score. Quests and
benefits are cards in the facts area, the benefits you have now are lit.

## Rules

- Everything that costs something or can't be undone asks first: war, denouncing, gifts, tribute, marriage, protection.
- A luxury they would like, or have for us, can be tapped: that opens the trade table with it already on it.
- An action that is not possible stays in its place, dimmed, and says why. A tap gives the reason in full (`ui/theme/DisabledReason.kt`).
- Declaring war names the deals it ends.
- Popups from other leaders use the same paper strip with the figure. Which of them may interrupt is decided in `RoutineAlerts`.

## Art slots

How a leader is shown, first match wins, mods included:
1. `LeaderIcons/<leader name>` in an atlas, upstream's slot for mods: inside a coin in the nation's colours.
2. `ExtraImages/LeaderIcons/<leader name>.jpg`: a painting, 640 x 640, in a frame. All leaders of the base rulesets have one. Upstream's Civilopedia looks in the same place.
   Below 110 units: `ExtraImages/LeaderFaces/<leader name>.png`, 192 x 192, round, in a ring of the nation's colour.
3. `Envoy`, the same two files: a hooded messenger painted in greys and tinted with the nation's colour, for leaders of mods.
4. City-states: `ExtraImages/LeaderIcons/City-<type>.jpg`, a painting of the place for each of the five types. Below 110 units, the coin in the city's colours from
   `tools/theme/build_scene.py`: `Theme/City<type>*.png` (temple, lighthouse, market hall, fortress, spires), or `Theme/City*.png` for types a mod adds.

Leaders with `ExtraImages/LeaderAnim/<leader name>.anim` and `.jpg` blink, breathe and change expression: `Leader-animation.md`.

The paintings are made by `tools/portraits/`. `LeaderPortraits` keeps the last three loaded (2.2 MB of texture memory each); the faces stay loaded (0.2 MB each).
Textures must be loaded in `act()` or a constructor, not in `draw()`: the batch of the UI keeps several textures bound and would show the wrong one.

## Code

Upstream's tables are untouched and still available: Options > Display > "Classic diplomacy screen".
New code is in `diplomacyscreen/scene/`. The parts without UI (`RelationshipSummary`, `DealMood`, `InfluenceScale`) are unit tested.

| File | What |
| --- | --- |
| `DiplomacyScene` | Layout, the row of civilizations, the paper, and what the desk shows |
| `LeaderFigure` | The painting, the coin for city-states, the scale, and `LeaderStrip` for the popups in `AlertPopup` and `TradePopup` |
| `MajorCivDesk`, `CityStateDesk`, `TradeDesk` | Facts and actions |

Mods can replace the paper with the skin element `DiplomacyScreen/Scene`, and the panels with `General/Panels/*`.
