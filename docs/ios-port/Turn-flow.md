# Turn flow and unit actions (audit items 9 and 4)

Touch platforms only (`GUI.isTouchPlatform`). Desktop keeps the upstream buttons, pages and keys.

## One button

The turn button sits bottom-right and always names the next thing that needs attention. Tapping it goes there.

Priority (`TurnAttention`):

1. blocking states: retry upload, AutoPlay, working, waiting for players
2. pick research
3. pick policy; once the picker was opened and closed without adopting, it moves to the end of this list, right before next turn
4. pick construction (the button names the city)
5. a unit needs orders
6. promotion, pantheon, religion, free great person
7. diplomacy: unanswered trade, move spies, world congress vote
8. next turn

Everything else that is also pending shows as a round badge above the button; tap a badge to go there.
Long-press offers **End turn anyway**, **Skip this unit** and **Next unit (decide later)**.

A promotion is offered once. Unciv lets you keep it for an instant heal, so it must not nag every turn.

The buttons top-left stay as navigation. With no research chosen the tech button reads "Technologies", not "Pick a tech!".

On phones the panel, the buttons top left, the minimap and the lens button have since been slimmed, see
[Selection-panel.md](Selection-panel.md). The wireframes show the layout before that.

## Wireframe, landscape

```
+----------------------------------------------------------------------------+
| =  nation    gold  science  happy  culture                turn  [Overview] |
| [policy][diplo]            (tutorial banner)                               |
|                                                             notifications  |
|                                   selected unit                            |
|                                                                 (o)(o)(o)  |  badges
| [Found][Explore][Fortify][Sleep][Skip][More]                   +---------+ |  action bar
| +----------------+        [tile info][lens][minimap]           |  NEXT   | |
| | <  Settler  >  |                                             |  THING  | |  turn button
| +----------------+                                             +---------+ |
+----------------------------------------------------------------------------+
```

## Wireframe, portrait

```
+--------------------------------+
| top bar                        |
| [policy][diplo]  notifications |
|                                |
|          selected unit         |
|                       [minimap]|  above the action bar
| [Fnd][Exp][For][Slp][Skp][...] |
| +------------+       (o)(o)    |
| | < Settler >|      [  NEXT  ] |
+-+------------+-----------------+
```

## Action bar

A row on top of the unit panel (now the [selection card](Selection-panel.md), a slim row in its place; upright the bar
also stays above the turn button), so it never covers the middle of the screen, where the selected unit or a new city is.
Six fixed slots of at least 44pt, each an icon with a short label. A slot with nothing to offer stays as an empty, dim
space, so the others never move.

| Slot | Offers (first that applies) |
|---|---|
| 1, highlighted | promote, found city, build improvement, repair, great person and religion actions, paradrop, air sweep, set up |
| 2 | stop (moving, exploring, automated), explore, automate (builders: automate before explore) |
| 3 | fortify, fortify until healed, guard |
| 4 | sleep, sleep until healed |
| 5 | skip |
| 6 | More: everything else; disband and gift sit apart at the bottom, in red, and ask first |

There is no "Move" action in Unciv: you tap the destination. Slot 2 holds the movement orders instead.

## Turn start

- Automated units move when the turn starts (the existing option, now on by default on touch), so no
  "Move automated units" tap.
- The turn opens on the first unit that needs orders, not on the capital.
