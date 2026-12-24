# What goes on in a city

Small things on the 3D map that tell how a city fares. Before and after: `screenshots/3d-buildings/life/before-after.jpg` (rows 1 and 3 before, 2 and 4
after); the films are beside it.

| What is seen | When | Who sees it |
|---|---|---|
| Smoke from hearths, soot from 1750 on, little steam from the Atomic era on; thick smoke over factories, workshops and power plants | always, at zoom 0.8 and closer | all who see the city |
| Banners in the wind on the square and at the gate | always | all |
| People, ox carts, coaches or cars in the streets, a boat at sea | close by; nobody is out during riots, fires or heavy damage | all |
| Scaffold, crane and a building that grows in four steps | something is being built and work has begun; wonders and public buildings at their final place, others at a house | the owner, a spy in the city, spectators |
| Blackened houses, then ruins and breached walls; without walls (always from the Modern era on) the front row of houses is shot open and towers are broken off | from 25, 45 and 75% of lost health, like the smoke of `Hit.smolder`, which rises from the burnt houses; heals with the city | as last seen |
| Barricades and fires | resistance | all |
| The founder's colours below the ruler's | puppet | all |
| Many burnt houses, fires | being razed | all |
| Fireworks at zoom 0.8 and closer: a rocket with a trail from the middle of the town, bursting right above the city's name into streaks that fall and go out ([still](screenshots/3d-buildings/life/fireworks.jpg), [film at zoom 1](screenshots/3d-buildings/life/fireworks-zoom-1.gif)); high flags all around, bunting, confetti, twice as many people | "We love the king day" | all |
| Dust and sparks at a new building, fireworks for a wonder, a ring for growth, the nation's colour over new land | after an update of the map | the owner |

**Where.** `CityCondition`: what may be known, part of a tile's signature, so a change builds the city anew. `CityDetails`: places everything.
`CityLife`: smoke, fires, confetti. `Fireworks`: rockets, for festivals and wonders. `CityMovers.kt`: banners, people, cranes, on the base `Moving` and in the one mesh of `Movers`, shared with the improvements. `Flourish.kt`: compares cities with the last update
and celebrates. Models: `tools/buildings3d/citylife.py`.

**Battery.** Nothing asks for frames of its own, except celebrations for 2 to 6 seconds. All else moves with the waves, at most ten times a second, and stops with
them 20 seconds after the last touch. Economy: banners and fires stand still, no people, no chimney smoke, no confetti, no fireworks at a festival (they would hang still), smaller celebrations. In the
fog everything stands still. Celebrations wait until no window covers the map; what happens out of view or zoomed far out is not shown.

Fireworks and confetti do not freeze with the rest, or they would hang in the air: from the moment the clock is about to stop no rocket starts, the clock runs on until the last is out (two seconds), and confetti fades (`Festivity`, [film](screenshots/3d-buildings/life/fireworks-end-when-idle.gif)). Whatever else flies one day needs the same. In the close-up of a wonder the flags of a festival are put away, as they hide it.

**Left out.** Lit windows and torches: the game has no night, and a passing cloud is too weak a reason.

**To look at it.** `ShowcaseMaker` has lines `state` (health, resisting, festive, puppet, razed, founder, work, done) and `player`.
