# Game feel

Small responses that make the touch UI feel alive. Phones and tablets only (`GUI.isTouchPlatform`); desktop is unchanged.

| Touch | Where |
|---|---|
| Haptics: light = picked up or ordered (unit, city, move, button, a blocked action), medium = done (end turn, attack), heavy = decided (unit destroyed, war declared, defeat), a double tap for victory, a captured city, a wonder, a new era, a golden age | `utils/Haptics.kt` |
| Every button gives way under the finger and springs back | `ui/components/feel/PressFeedback.kt`, added to each stage in `BaseScreen` |
| Popups, the tile card, the battle panel, the lens chips and notification texts ease in (0.16 s) | `ui/components/feel/Appear.kt` |
| Gold, science, happiness and culture count to their new value and their icon swells | `ui/components/feel/StatMemory.kt`, compact top bar (phones) |
| While others play, the turn button names whose turn it is ("Unknown civilization" if not met) | `GameInfo.nextTurn` -> `NextTurnProgress.showPlaying` |
| "Turn 12 · 3600 BC" at the start of a turn; taps go through | `status/TurnRibbon.kt` |

**Haptics** use libGDX `Input.vibrate(Input.VibrationType)`; the iOS backend (`IOSHaptics`) turns LIGHT, MEDIUM and HEAVY into
`UIImpactFeedbackGenerator`. `IOSLauncher` sets `useHaptics`. Switch: Options > Sound > "Vibration". **Not felt on a device yet.**

**Battery.** Every animation is finite, waits use a `Timer`, and nothing draws while idle. Nothing delays a tap: the animated actors
take touches from their first frame.

Already covered elsewhere: the banners for era, wonder, golden age and technology with their sounds (`Reward-moments.md`), and the
camera glide to a tapped notification.

Screenshots (GIF): `screenshots/game-feel/`.
