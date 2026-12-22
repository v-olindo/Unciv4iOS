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
| War declared on you | alert | leader's words | | - | War, voice |
| City captured | state | city | Show | - | |
| Wonder completed | alert | effect, quote, city, picture if a mod has one | Show | construction | Wonder |
| City founded | state | city, number of cities | | - (the action has one) | |
| Natural wonder found | state | its yields | Show | chimes | |
| Great person born | state | what they can do | Show | choir | |
| Technology | alert | what it unlocks, quote | Choose research, if nothing is queued | chimes | Researched |
| New era | state | new policy branches | | chimes | |
| Golden age begins, ends | alert, state | turns, counting up | | choir, - | Golden |
| Policy branch completed | state | its bonus | | policy | |
| Pantheon, religion founded or enhanced | state | beliefs | | choir | |
| Wonder lost to another civilization | state | who built it, if known | | - | |
| Victory, defeat | game | then the victory screen | | - | victory screen's |

First contact belongs to the diplomacy redesign (claude/city-screen). Other civilizations' news stay notifications.

## Setting

Options > Display > "Reward moments": **Full** (cards), **Brief** (one toast for all), **Off** (nothing; a declaration of war is still a toast).
The notification list has everything in all three.

## How it works

`ui/screens/worldscreen/moments/`

- `Moment`, `MomentKind`: what happened, as plain data. The order of `MomentKind` is the order on screen.
- `MomentTracker`: compares the civilization with how it looked at the last update. Nothing is added to saves, which stay compatible
  with upstream. No comparison after loading another game or another turn, or a hundred old milestones would show up.
- `Moments`: collects, applies the setting, asks for the camera. Called from `WorldScreen.update` before any other popup.
- `MomentContent`: texts and icons. `wonderArt` is the slot for future pictures.
- `MomentPopup`, `MomentCard`: presentation. All animations are finite, so rendering goes back to idle.

**Camera.** On the 3D map the camera flies to the place by itself (`WorldMapHolder.setCenterPosition` does that in 3D too).
TODO for claude/3d-world: a closer, slower orbit around the city would suit wonders. On the 2D map the view only moves with "Show".

**Haptics.** `Haptics.light()` uses libGDX's `Input.vibrate(LIGHT)`, for moments and the turn button. The iOS launcher has to set
`useHaptics`, no native code. Switch: Options > Sound > "Vibration".

## Missing audio

The repo has no fanfare. The sounds above are the closest existing ones. Wanted, original or openly licensed, 1 to 3 seconds each:

- era: brass and choir swell; golden age: bright rising strings or bells; war: low drum and horn;
- city founded: short warm brass; city captured: drum roll with a cymbal; wonder: big fanfare;
- wonder lost, golden age over: soft falling phrase; victory and defeat: 5 to 8 seconds.

Music moods (`Golden`, `War`, `Wonder`, `Researched`) are requested as before, but only play with a music mod: the repo ships no such tracks.

## Checked

In the sim: `screenshots/moments/unroll-strip.png` (0 to 0.6 s), `portrait.png`, `wonder-3d.png`.
Rendering goes idle: 2 frames in 2 seconds with a card open, and after closing it. While the animated tutorial banner is on
screen the world screen redraws all the time, with or without moments; that was so before.

The iOS launcher caps rendering at 30 frames per second (`preferredFramesPerSecond`), so moments run at 30 there, not 60.

Nothing has run on a device: haptics, sound level and frame rate are open. New strings have no translations yet.

On the 3D map, cards for wonders, natural wonders and new or captured cities stand at the right while the camera goes close to the place (`MomentPopup.showOnMap`, see "Close-ups" in 3D-architecture.md). In portrait the camera only centres on it.
