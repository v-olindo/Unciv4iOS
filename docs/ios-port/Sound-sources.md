# Sounds for reward moments: what is wanted, and where to get it

**Host needed: `opengameart.org`.** It has a candidate for every row, downloads need no login, and it mirrors Kenney's jingles.
Second choice: `freesound.org` with `cdn.freesound.org`; the originals there need a login. `kenney.nl` is not needed.

Nothing here has been heard or downloaded. Licences are as web search results gave them on 2026-12-22 and must be confirmed on
each page before a file is added. Then: trim to length, fade out, match the loudness of `chimes.mp3`, save as mp3 (this build has no
Ogg support on iOS by default), and credit it in `docs/Credits.md`, also for CC0.

| Moment | Wanted | First candidate | Reported licence | Alternative |
|---|---|---|---|---|
| New era | brass and choir swell, 3 s | [Just a random fanfare](https://opengameart.org/content/just-a-random-fanfare), Spring Spring | CC0 | [Fanfares](https://opengameart.org/content/fanfares), Spring Spring (CC BY / BY-SA) |
| Wonder | big fanfare, 3 s | [Victory fanfare short](https://opengameart.org/content/victory-fanfare-short), cynicmusic | CC0, but the page asks to contact the author: read it | [Fanfare 0](https://opengameart.org/content/fanfare-0) (CC BY 3.0) |
| Victory | 5 to 8 s | [Victory](https://opengameart.org/content/victory), Umplix | CC0 | [Transformansion ending](https://opengameart.org/content/transformansion-ending) (CC0); [Orchestral victory fanfare](https://freesound.org/people/Sheyvan/sounds/470083), 4.5 s (licence not shown) |
| Defeat | 5 to 8 s, falling | [Game Over](https://opengameart.org/content/game-over), Kistol, strings | CC0 | [Game Over](https://opengameart.org/content/game-over-8), Umplix (CC0) |
| War declared | low horn and drum, 2 s | [Their coming, generic horn sound](https://opengameart.org/content/their-coming-generic-horn-sound) | not shown | [Battle Horn](https://freesound.org/s/188815), Porphyr (not shown) |
| City captured | drums, cymbal, 2 s | cut from [Horde War Drums loop](https://opengameart.org/content/horde-war-drums-loop) | CC0 | [Fantasy music and drum loops](https://opengameart.org/content/fantasy-music-and-drum-loops-pack) (CC BY 4.0) |
| City founded | short warm brass, 1 s | one of [85 short music jingles](https://lpc.opengameart.org/node/22000), Kenney | CC0 | |
| Golden age begins | bright bells or strings, 3 s | [Pleasing bell](https://opengameart.org/content/pleasing-bell-sound-effect), Spring Spring | CC0 | Kenney's jingles |
| Golden age ends, wonder lost | soft falling phrase, 2 s | cut from [Something sad](https://opengameart.org/content/something-sad), gearfox98 | CC0 | Kenney's jingles |

A set from one source sounds more of a piece than nine strangers. If Kenney's jingles have an orchestral enough group, prefer it for the
short ones and use single fanfares only for era, wonder and victory.

To wire one up: add it to `UncivSound`, and set `sound` in `MomentContent`.
