# Reward moments

Audit items 21 and 13: milestones deserve more than a toast, but must never get in the way.

## What the player sees

```
            dimmed world map
      +==============================+   parchment, unrolls in 0.3 s
      |          TECHNOLOGY          |
      |             (icon)           |   pops in
      |           Education          |
      |        ------<>------        |   brass rule, grows from the middle
      |  (i) University  (i) Oxford..|
      |   "Education is the best ..."|
      |      [ Choose research ]     |   only where there is something to do next
      +==============================+
         Tap to continue     1/3   [Skip all]
```

- News is paper (`Design-system.md`), so a moment is a parchment card.
- A tap anywhere goes on, also while it still unrolls. Several moments follow each other; "Skip all" ends them. Taps in the first
  quarter of a second are ignored, as they were meant for the map.
- The brass button leads away, so it only shows on the last card. Nothing after it gets lost.
- Decisions (annex a city, answer a demand) stay normal popups, and come after the moments.

## Which

| Moment | Source | Shows | Button | Sound | Music mood |
|---|---|---|---|---|---|
| War declared on you | alert | leader's words | | horn | War, voice |
| City captured | state | city | Show | drums | |
| Wonder completed | alert | effect, quote, city, picture if a mod has one | Show | fanfare | Wonder |
| City founded | state | city, number of cities | | short jingle | |
| Natural wonder found | state | its yields | Show | chimes | |
| Great person born | state | what they can do | Show | choir | |
| Technology | alert | what it unlocks, quote | Choose research, if nothing is queued | chimes | Researched |
| New era | state | new policy branches | | short fanfare | |
| Golden age begins, ends | alert, state | turns, counting up | | jingle, sad strings | Golden |
| Policy branch completed | state | its bonus | | policy | |
| Pantheon, religion founded or enhanced | state | beliefs | | choir | |
| Wonder lost to another civilization | state | who built it, if known | | falling jingle | |
| Victory, defeat | game | then the victory screen | | own piece each | victory screen's |

First contact belongs to the diplomacy redesign (claude/city-screen). Other civilizations' news stay notifications.

## Setting

Options > Display > "Reward moments": **Full** (cards), **Brief** (one toast for all), **Off** (nothing; a declaration of war is still a toast).
The notification list has everything in all three.

## How it works

`ui/screens/worldscreen/moments/`

- `Moment`, `MomentKind`: what happened, as plain data. The order of `MomentKind` is the order on screen.
- Era emblems: `EraIcons/<era name>`, or `EraIcons/Era` for eras of mods that bring none. Drawn by `tools/theme/build_era_emblems.js`.
- A city counts as captured if its last owner is at war with us, whether it's annexed, made a puppet or razed. Bought, married and
  liberated cities don't.
- While a card is open the whole HUD is hidden, for every kind of moment, in 2D and 3D: anything on the stage except the map and popups.
  An active lens is paused (`LensController.isPaused`), or its colors would lie over the close-up. Toasts wait. `screenshots/moments/war.png`
- `MomentTracker`: compares the civilization with how it looked at the last update. Nothing is added to saves, which stay compatible
  with upstream. No comparison after loading another game or another turn, or a hundred old milestones would show up.
- `Moments`: collects, applies the setting, asks for the camera. Called from `WorldScreen.update` before any other popup.
- `MomentContent`: texts, icons, pictures.
- `MomentPopup`, `MomentCard`: presentation. All animations are finite, so rendering goes back to idle.

**Events.** Wonder, era, golden age, victory and defeat open with a banner: the emblem before the sun's rays, in the color of the era.
A picture replaces both if there is one: `MomentContent.wonderPicture` returns a mod's `WonderImages/<name>` (about 3:1).

**Camera.** On the 3D map the HUD hides, the card moves aside, and the camera flies to the place (`WorldMapHolder.setCenterPosition` does that in 3D too).
For wonders, natural wonders and founded or captured cities the camera goes low and close and swings slowly (landscape only). On the 2D map the view only moves with "Show".

**Haptics.** `Haptics.light()` uses libGDX's `Input.vibrate(LIGHT)`, for moments and the turn button. The iOS launcher has to set
`useHaptics`, no native code. Switch: Options > Sound > "Vibration".

## Audio

Which file is whose, how they were made, and the built-in music: `Sound-sources.md`.
Music moods are requested as before. The app has tracks for `Golden`, `War`, `Victory` and `Defeat`; `Wonder` and `Researched` need a music mod.

## Checked

In the sim: `screenshots/moments/unroll-strip.png` (0 to 0.6 s), `portrait.png`, `wonder-3d.png`, `era.png`.
Every kind was on screen at least once except "religion enhanced". Off, chosen in the options, shows nothing but a war toast, and
survives a restart.
Rendering goes idle: 2 frames in 2 seconds with a card open, and after closing it. While the animated tutorial banner is on
screen the world screen redraws all the time, with or without moments; that was so before.

The iOS launcher caps rendering at 30 frames per second (`preferredFramesPerSecond`), so moments run at 30 there, not 60.

Nothing has run on a device: haptics, sound level and frame rate are open. New strings have no translations yet.

On the 3D map, cards for wonders, natural wonders and new or captured cities stand at the right while the camera goes close to the place (`MomentPopup.showOnMap`, see "Close-ups" in 3D-architecture.md). In portrait it goes close too, a little further off, and keeps the place in the middle of the room above the card.
