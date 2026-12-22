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

## Music: candidates only

`MusicController` has the moods (`Peace`, `War`, `Golden`, `Wonder`, `Victory`, `Defeat`, `Ambient`, ...), but it only looks into the player's own
`music/` folder and into mods. Nothing inside the app is played, so shipping tracks needs new code. Until then they work without
any code as a mod: `mods/<name>/music/<title> - <Mood>.mp3`.

Licences read on each page on 2026-12-22, nothing downloaded or heard:

| Mood | Track | Licence |
|---|---|---|
| Peace, Ambient | [Medieval: Harvest Season](https://opengameart.org/content/medieval-harvest-season), RandomMind | CC0 |
| Peace, Ambient | [Medieval: The Bard's Tale](https://opengameart.org/content/medieval-the-bards-tale), RandomMind | CC0 |
| Peace, Ambient | [Nimueh's Gift](https://opengameart.org/content/medieval-fantasy-ambient-music-nimuehs-gift), Elyvilon, four tracks | CC BY 4.0 |
| Golden, Wonder | [Medieval: King's Feast](https://opengameart.org/content/medieval-kings-feast), RandomMind | CC0 |
| Golden, Victory | [Medieval: Rejoicing](https://opengameart.org/content/medieval-rejoicing), RandomMind | CC0 |
| War | [War Theme](https://opengameart.org/content/war-theme), Spring Spring | CC0 |
| War | [Battle Theme A](https://opengameart.org/content/battle-theme-a), cynicmusic | CC0 |
| War | [Battle March](https://opengameart.org/content/battle-march-epic-orchestral-music-loop), PlayOnLoop | CC BY 3.0 |
| Defeat | [Laments of the War](https://opengameart.org/content/laments-of-the-war), Cethiel | CC0 |

RandomMind's set is from one hand and all CC0: the best start for peace. Ogg files need converting, as this iOS build plays none by default.
