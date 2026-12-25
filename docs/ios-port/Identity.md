# Whose app is it: names left over from the fork this one comes from

Only a list, nothing has been changed. "aishuati" and "jerry8870" belong to whoever made the iOS port before this repository.

**Decide before the first installation on a phone:** Apple gives a bundle identifier to one developer team only. If `com.aishuati.unciv` is registered by its former owner, Xcode refuses to sign with it for another team. Whether it is registered was not checked; only signing will tell. On a simulator it does not matter.

An app with another identifier is another app to iOS: saves of the old one stay with the old one.

| What | Now | Where |
|---|---|---|
| Bundle identifier | `com.aishuati.unciv` | `ios/robovm.properties` (`app.id`), the one that counts |
| | | `ios/build.gradle.kts` (`expectedIosBundleId`), refuses to build with any other |
| | | `ios/xcode/UncivRuntime.xcodeproj/project.pbxproj`, twice |
| | | `ios-uitests/`: `UncivUITests.xcodeproj/project.pbxproj` twice (`.uitests`), `UncivLaunchTests.swift`, `UncivGameplayDriverTests.swift`, `UncivDocumentPickerTests.swift`, `verify-installed-app.sh`, `README.md` |
| | | `ios/README.md`, `docs/ios-port/Benchmark.md`. `scripts/ios-sim.sh` reads it from `robovm.properties` |
| Achievement ids | `com.aishuati.unciv.achievement...` | `core/.../achievements/AchievementCatalog.kt`, `AchievementFoundationTest.kt`. Only used with Game Center, which this build does not have |
| Name under the icon | `Unciv4iOS` | `ios/robovm.properties` (`app.name`), `ios/build.gradle.kts` (`expectedIosAppName`) |
| Name of the program | `UncivIOSPOC` | `ios/robovm.properties` (`app.executable`), `ios/xcode/`, `ios-uitests/`. Not seen by players |
| Version | `4.21.14`, build 1 | `ios/robovm.properties`, `ios/build.gradle.kts`. The game says 4.22.5 |
| Signing team | none | `ios/robovm.properties` (`teamID=`), and the build refuses one there |
| Older identifier | `com.unciv.app.poc` | `ios/README.md`, only mentioned |
| Links of the game to its source | `v-olindo/Unciv4iOS`, ours | `core/.../Constants.kt`; iOS adds the commit. Nothing to do |
| Links to `jerry8870/Unciv4iOS` | the former fork | `README.md`, `docs/index.md`, `.github/ISSUE_TEMPLATE/` (2 files), comments in `ImagePacker.kt`, `AndroidImagePacker.kt` and `android/build.gradle.kts`, the store texts in `fastlane/`, and the translations of one text in the language files |
| Wiki, multiplayer server | `yairm210.github.io/Unciv`, `uncivserver.xyz` | `core/.../Constants.kt`. Those of Unciv itself, still right |

In `ios/` there are no links to `jerry8870`.

**To change the identifier:** the first two rows together, then the Xcode project and the UI tests; `./gradlew :ios:verifyIosConfiguration` tells whether the first two agree.
