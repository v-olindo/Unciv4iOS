# Whose app is it

| What | Now | Where |
|---|---|---|
| Bundle identifier | `com.vincentolindo.unciv4ios`, the owner's, since 25 December 2026 | `ios/robovm.properties` (`app.id`) counts; `ios/build.gradle.kts` refuses any other. Also in `ios/xcode/`, `ios-uitests/` and the docs. `scripts/ios-sim.sh` reads it from `robovm.properties` |
| Signing team | in no file of this repository | `-PteamID=...` or `~/.gradle/gradle.properties`, see [ios/README.md](../../ios/README.md#on-the-owners-iphone) |
| Achievement ids for Game Center | `com.vincentolindo.unciv4ios.achievement...` | `AchievementCatalog.gameCenterId`. Only a text put together there, asked for by a test and nothing else. This build has no Game Center, and progress is saved under short ids such as `N01`, so changing it lost nothing |

**Still from the fork this one comes from, for the owner to decide:**

| What | Now | Where |
|---|---|---|
| Name under the icon | `Unciv4iOS` | `ios/robovm.properties` (`app.name`), `ios/build.gradle.kts` |
| Name of the program | `UncivIOSPOC` | `ios/robovm.properties` (`app.executable`), `ios/xcode/`, `ios-uitests/`. Not seen by players |
| Version | that of the game (`BuildConfig.appVersion`), build 1 | set by `generateRoboVmProperties` in `ios/build.gradle.kts`; the build number in `ios/robovm.properties` |
| Links to `jerry8870/Unciv4iOS` | the former fork | `README.md`, `docs/index.md`, `.github/ISSUE_TEMPLATE/` (2 files), comments in `ImagePacker.kt`, `AndroidImagePacker.kt` and `android/build.gradle.kts`, the store texts in `fastlane/`, and one text in the language files |

Links in the game itself go to `v-olindo/Unciv4iOS`, those to the wiki and the multiplayer server to Unciv's own.
