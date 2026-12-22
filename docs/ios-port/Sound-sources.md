# Sounds and music for moments

**Nobody has listened to these yet.** They were chosen by title, description, loudness over time and pitch contour. Please audition
them on the device: Full moments, sound effects on.

## Sounds in the game

All from OpenGameArt.org, all CC0, each licence read on its own page on 2026-12-22. Credits: `docs/Credits.md`.
mp3, 44.1 kHz stereo, 96 kbit/s, about 490 KB together. `tools/build_moment_sounds.sh` repeats the cuts from the original downloads.

| File `sounds/moment*.mp3` | Moment | Cut from | Length | Peak |
|---|---|---|---|---|
| Era | new era | Just a random fanfare, first phrase | 2.6 s | -12.7 dB |
| Wonder | wonder completed | Just a random fanfare, nearly all | 8.3 s | -13.1 dB |
| Victory | victory | Victory (Umplix) | 7.0 s | -11.8 dB |
| Defeat | defeat | Game Over (Kistol), first half | 8.0 s | -10.8 dB |
| War | war declared on you | Their Coming, version 3 | 4.2 s | -15.6 dB |
| CityCaptured | city captured | Horde War Drums, about two bars | 4.0 s | -14.8 dB |
| CityFounded | city founded | Kenney, pizzicato 10 | 0.8 s | -15.0 dB |
| GoldenAge | golden age begins | Kenney, steel 02, five rising notes | 1.4 s | -11.9 dB |
| GoldenAgeEnd | golden age ends | Something sad, first bars, much amplified | 3.0 s | -13.0 dB |
| WonderLost | wonder lost | Kenney, pizzicato 01, falling notes | 1.0 s | -15.6 dB |

The loudest quarter second of each is set to -20 dB RMS; `chimes.mp3` has -21.4. Technology, natural wonders, great people, policies and
religion keep the sounds the game had. The next card stops the sound of the last one.

Not used: "Victory" by celestialghost8 and "Victory!" by jkfite01 (8-bit), "Fanfares" by Spring Spring (made for a boxing game),
"Pleasing bell" (0.6 s and very quiet).

**Founding a city** also plays `chimes`, from the unit action, just before. If that is too much, make `MomentCityFounded` silent.

## Music in the game

**Nobody has listened to these either.** Chosen by title, description, loudness over time and stereo picture. Whether they sound right, are
calm enough for an hour, or resemble some other game's music is for an ear to decide.

All from OpenGameArt.org, licences read on each page on 2026-12-22.

| File `bundledMusic/` | Author, licence | Length | Plays | Why |
|---|---|---|---|---|
| Fantasy Orchestral Theme - Menu | [Joth](https://opengameart.org/content/fantasy-orchestral-theme), CC0 | 3:06 | start of the app | made as an opening theme; quiet start, grows, ends quietly |
| Harvest Season - Ambient | [RandomMind](https://opengameart.org/content/medieval-harvest-season), CC0 | 3:30 | peace, and after any track | long, soft start. Then even and dense, so check that it is calm enough |
| The Bard's Tale - Ambient | [RandomMind](https://opengameart.org/content/medieval-the-bards-tale), CC0 | 2:33 | same | the most dynamic one, with quiet stretches |
| Quarry of the Menhir Carver - Peace | [Elyvilon](https://opengameart.org/content/medieval-fantasy-ambient-music-nimuehs-gift), CC BY 4.0 | 3:34 | same | from an album described as ambient; few note onsets, even |
| War Theme - War | [Spring Spring](https://opengameart.org/content/war-theme), CC0 | 2:23 | war | "an orchestral war theme"; very even. First half, ends in the quiet bridge |
| King's Feast - Golden | [RandomMind](https://opengameart.org/content/medieval-kings-feast), CC0 | 2:07 | golden age begins | same hand as the peace tracks, livelier |
| Rejoicing - Victory | [RandomMind](https://opengameart.org/content/medieval-rejoicing), CC0 | 1:40 | victory screen | title, and it builds up |
| Laments of the War - Defeat | [Cethiel](https://opengameart.org/content/laments-of-the-war), CC0 | 1:39 | defeat, also of others | title; slowest of all. First part of 3:48 |

mp3, 44.1 kHz stereo, 96 kbit/s, 14.8 MB together; the test allows 15. Mp3 because this iOS build plays no Ogg by default.
Each track is turned down to -21.5 LUFS and not compressed. The game plays music at 60 % of its slider and sounds at 100 %, so with equal
sliders the loudest quarter second is at least 1.8 dB below that of the moment sounds, and the average well below. In mono they lose
0.3 to 2.6 dB (most: War Theme), so nothing cancels out.

**Swapping one:** replace the file in `android/assets/bundledMusic`, named `Title - Mood.mp3`. Nothing else refers to the names. More files
per mood are fine. `tools/build_bundled_music.sh` has one line per track and repeats the cuts and levels from the original downloads.

**Rules** (`ui/audio/BundledMusic.kt`, called from `MusicController.chooseTrack`):
- The player's `music/` folder and mods come first; these play only when neither has a match. A player who once used "Download music" has
  *Thatched Villagers - Ambient* there, which then plays instead of the calm tracks. Delete that file to hear them.
- They belong to a mood, never to a nation or wonder. Ambient and Peace are the same. The track heard longest ago comes next.
- The game asks for Peace or War every ten turns. That changes nothing if the current track fits, or if it is the golden age one.
- Great wonders, technologies and nation themes have no track, the music just goes on.
- Tracks are streamed, one at a time. At volume 0 none is loaded.
- Packaged desktop builds (one jar) can't list the folder and stay silent. Seen working when run from the project; iOS and Android are not tried yet.

**In reserve**, licence read, not in the game:
- Calm: [The Old Tower Inn](https://opengameart.org/content/medieval-the-old-tower-inn), RandomMind, CC0, 1:45;
  [calm theme](https://opengameart.org/content/calm-theme), pebonius, CC0, 1:57;
  [Calming RPG Town Theme](https://opengameart.org/content/calming-rpg-town-theme), Destin715, CC0, 1:28, softest of all.
- War: [Battle Theme A](https://opengameart.org/content/battle-theme-a), cynicmusic, CC0, 1:36, dense and loud throughout;
  [Battle March](https://opengameart.org/content/battle-march-epic-orchestral-music-loop), PlayOnLoop, CC BY 3.0.
- Golden: *Noonday Feast of the Jolly Friar*, from the same album as the quarry, 1:19.

Not taken: [Orchestral Adventure](https://opengameart.org/content/orchestral-adventure), which its author likens to a well-known game's music.
