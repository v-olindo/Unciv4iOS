# Why the AI world is so peaceful on big maps

Playtest 11, item 8. **By default no AI behaviour is changed**; option 1 below exists as a game option that is off. The diplomacy and war code involved
is upstream Unciv's: the fork has no commits in it.

## What the playtest save shows (turn 281, Huge, 20 majors, 30 city-states, Quick, Prince)

- All 306 AI-to-AI relations are **Ally**. 177 are defensive pacts, 191 carry a declaration of friendship.
- Median opinion is +309 (Ally starts at 80). Mean contribution of the modifiers:
  `DeclaredFriendshipWithOurAllies` **+150**, `SignedDefensivePactWithOurAllies` +46, `OpenBorders` +31,
  `DeclarationOfFriendship` +24, `YearsOfPeace` +16, the rest under 7.
- No AI has a positive motivation to attack any other AI (106 neighbouring pairs, all negative).

## Cause

`DiplomacyManager.setFriendshipBasedModifier` adds **+15 for every common friend who is our Ally** (+5 for a
Friend), with no upper limit; `setDefensivePactBasedModifier` does the same for pacts. Each new friendship makes
others Allies, which raises the next bonus. The more civs there are, the further it runs (from the code; games
with fewer civs were not measured). Difficulty does not enter war desire except through AI unit cost, and game
speed only scales how long opinions take to settle.

## Measured

AI-only games with the playtest setup, to turn 275. "Wars" are pairs of major civs at war; per 25 turns.
Base: 4 games (one only to turn 200, see Crash below). Others: 3 games. Small samples, one map type, no human.

| | turns 101-200: wars / declared / cities taken | turns 201-275: wars / declared / cities taken | Ally, turns 201-275 |
|---|---|---|---|
| Unchanged | 0.7 / 1.2 / 1.4 | 2.2 / 4.3 / 4.0 | 82% |
| Cap the two chain bonuses (15 and 10) | 0.9 / 1.9 / 1.7 | 2.4 / 5.7 / 4.0 | 37% |
| Caps + 20 war motivation against majors | 2.9 / 5.7 / 5.5 | 3.9 / 7.4 / 9.9 | 21% |

Majors alive at turn 275: unchanged 16-19 of 20, capped 17-19, caps + motivation 12-17.
Turns 1-100 had wars only in the last variant (0.9 at once).

The unchanged numbers match the playtest (0-2 wars at each check).

## Re-measured with the shipped option

The same setup and measures with `GameParameters.aggressiveWorld` off and on, seeds 23, 101 and 202 for both,
all six games to turn 275. This replaces the estimate from the experiment above for what the option does.

| | turns 101-200: wars / declared / cities taken | turns 201-275: wars / declared / cities taken | Ally, turns 201-275 |
|---|---|---|---|
| Off | 1.1 / 2.0 / 2.2 | 1.4 / 3.3 / 3.9 | 83% |
| On | 3.4 / 5.8 / 4.4 | 4.3 / 7.9 / 7.0 | 25% |

About three times the wars and twice the cities changing hands. Turns 1-100: wars 0.3 off, 1.0 on. Majors alive at
turn 275: 16-18 of 20 off, 15-17 on. Three games each, so treat the figures as rough: single games ranged from
0.4 to 1.9 wars off and 2.7 to 4.8 on (turns 101-275).

## Options

1. **Game option "Aggressive world" (recommended), off by default:** the two caps plus about +20 war motivation
   against majors. Three to four times the wars in mid game, earlier first wars, more than twice the cities taken
   late. Risks: the human is attacked more too; weak civs die (8 of 20 in one game); more AI attacks mean longer
   replays and more war cards; values are from 3 games and need tuning.
2. **Caps only, as a fix for everyone:** ends the all-Ally world but barely adds war (2.4 against 2.2). Low risk;
   changes how diplomacy feels, and differs from upstream.
3. **Limit friendships per AI** (for example 3): attacks the chain at its source. Not measured.
4. **Leave it:** choose Raging barbarians or play Domination for fights. Nothing about the AI changes.

The option would be a new field in `GameParameters` (older saves read it as off), and the two places above and
`MotivationToAttackAutomation` would read it.

## The "Aggressive World" game option (help text source)

Under New game → Advanced settings, **off** unless chosen; saved with the game, so it cannot change mid-game.
In short: *The computer players go to war far more often.*

It does exactly the third row of the table above, and no more:
the opinion bonus for "declared friendship with our allies" stops at 15, the one for "signed a defensive pact
with our ally" at 10, and war against another major civ gets +20 motivation (the human included).
Expect: more wars before turn 100, about three times the wars from then on, about twice the cities changing
hands, some civs wiped out, and longer replays at turn start. Code:
`logic/civilization/diplomacy/AggressiveWorld.kt`.

## Crash found while measuring (unchanged game logic)

Seed 23, between turns 200 and 225, in `GameInfo.nextTurn`:
`IllegalStateException: Unit Companion Cavalry of Greece ... (Ocean; Settler, Catapult) can't be put in tile,
reason: TileIsNotEmpty`, from `NextTurnAutomation.automateSettlerEscorting` →
`UnitMovement.swapMoveToTile`. The unit being swapped with does not leave the tile, and putting the escort
there throws. In a real game this would interrupt Next Turn. Upstream code. Seen once in 10 games. **Fixed since**: the swap is called off, and a failure in one unit's
automation no longer ends the turn.
