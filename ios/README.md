# Unciv iOS

This module ports the Unciv `4.21.14` compatibility baseline to iPhone and iPad
with MobiVM `2.3.26` and libGDX `1.14.2`. The universal application is simulator
first, full-screen and single-scene. Display settings offer Landscape (default),
Portrait and Auto, plus an independent “Extend to fullscreen” preference
(default on). When enabled, the map and the backgrounds extend beyond the safe
insets, under the Dynamic Island and the home indicator; buttons and text stay
inside them. Split View, Stage Manager resizing, multiple windows and Mac Catalyst
are outside the current scope. Its
bundle identifier is `com.vincentolindo.unciv4ios`, display name is `Unciv4iOS`, bundle
build is `1`, and deployment target is iOS `15.0`.

The iOS 26.5 runtime warns that `UIRequiresFullScreen` will eventually be
ignored and that all orientations will eventually be required. This build
intentionally retains `UIRequiresFullScreen=true` for its full-screen
iPad scope. Supporting a future resizable-window model is a separate
migration and is not implied by this port.

The bundle identifier is the owner's own since 25 December 2026. iOS treats an app
with another identifier as another app, so a copy installed before that (or a
`com.unciv.app.poc` build) stays beside this one and keeps its saves.

The repository-owned [`ios-backend`](../ios-backend/README.md) module repackages
the pinned libGDX MetalANGLE backend as `1.14.2-unciv.1`. It replaces only
`IOSApplication*` and creates the window from `UIWindowScene`; it does not use
`mavenLocal()` or commit the upstream native frameworks.

## Build checks

An installed Xcode iOS SDK and an Apple-silicon simulator are required.

```bash
./gradlew --no-configuration-cache \
    :ios:check :ios-backend:check

./gradlew --no-configuration-cache :ios:verifyRoboVmApiCompatibility

./gradlew --no-configuration-cache :ios:robovmArchive \
    -PiosSkipSigning=true \
    -Probovm.arch=arm64 \
    -Probovm.archs=arm64
```

`:ios:verifyRoboVmApiCompatibility` checks the Java 8 class-file ceiling and
unsupported bytecode features in the `core`, `ios`, and repository-owned
`ios-backend` main outputs. It also resolves class, method, field, and access-mode
references in JDK and RoboVM platform namespaces against the pinned MobiVM
`2.3.26` platform jars, using the iOS runtime classpath for supporting types. It
does not audit bytecode inside other dependencies (including force-linked
dependencies), compile Android or Desktop, run AOT, or inspect test bytecode.
Force-link patterns are still checked for matches. The report is written to
`ios/build/default/reports/robovm-api-compatibility.txt`.

`:ios:check` runs the gate. `:ios:createIPA` and `:ios:robovmArchive` run it
before RoboVM AOT compilation. The check is static: reflection and other
dynamically selected classes, Objective-C selectors/native symbols, iOS
availability, and device behavior still require archive and runtime tests.

The iOS module builds independently using the checked-in configuration.
It uses default libGDX audio for MP3 and has no cloud sync, support-purchase or
platform password-store implementation. OGG files cannot be played, see "Audio".

## Optional runtime source sets

The public extension contract is `IOSRuntimeFeatures`. A separate runtime can
be compiled directly into RoboVM AOT using these optional Gradle parameters:

```text
-PiosExtensionSourceDir=/absolute/main       # contains kotlin/ and java/
-PiosExtensionTestSourceDir=/absolute/test   # contains kotlin/ and java/
-PiosMainClass=qualified.Launcher
-PiosRoboVmConfig=/absolute/robovm.xml
-PiosRoboVmProperties=/absolute/robovm.properties
```

Inputs stay in their original directory. Default output goes to
`ios/build/default`; extension output goes to `ios/build/extension`. Native
libraries and any extension-specific signing entitlements are supplied by the
external config. Release configuration and upload tooling are maintained outside
this repository.

## Simulator

On a Mac, with a simulator of the owner's phone, an iPhone 16 Pro (`DEVICE=` or
`UDID=` for another; `--create` is UNTESTED, as is whether Xcode 27.2 has it):

```bash
scripts/ios-sim.sh --create             # once, if there is none
scripts/ios-sim.sh                      # build, install, start
scripts/ios-sim.sh --benchmark=all      # and play the benchmark
```

What it does, step by step. The first Simulator run of this fork (24 December
2026, iPhone 16 simulator, iOS 26.5, arm64, Xcode 27.2) used these commands:

```bash
# builds; the app is in ios/build/default/robovm.tmp. scripts/ios-sim.sh does all of this
./gradlew --no-configuration-cache :ios:launchIPhoneSimulator \
    -Probovm.arch=arm64 -PiosSkipSigning=true
xcrun simctl install <UDID> ios/build/default/robovm.tmp/UncivIOSPOC.app
xcrun simctl launch --console-pty <UDID> com.vincentolindo.unciv4ios
```

Not with `-Probovm.skipLaunch=true`: then no `.app` is made. `launchIPhoneSimulator` builds it, but its launch
step logged `Unable to find application named 'Simulator'`, installed nothing and
still ended with `BUILD SUCCESSFUL`. So a successful build says nothing about the
app having been started.

To select the exact simulator and SDK instead of relying on MobiVM's best match:

```bash
./gradlew --no-configuration-cache :ios:launchIPadSimulator \
    -Probovm.arch=arm64 \
    -Probovm.device.name="iPad mini (A17 Pro)" \
    -Probovm.sdk.version=26.5 \
    -PiosSkipSigning=true
```

The UI-test-only Xcode project in [`ios-uitests`](../ios-uitests/README.md)
launches an already installed app by bundle identifier. Its blocking tests
verify foreground launch, the opt-in accessibility markers, and the native
custom-location document-picker flow. Build that instrumented app explicitly
with `-PiosUiTestBuild=true`; the default production source set and entry point
contain no UI-test classes or markers. Device launch, archive, and IPA tasks
reject the UI-test property so the instrumented variant cannot be packaged
accidentally. The tests passed on the fixed iPhone 13 mini simulator.

## Benchmark

`--benchmark` as a launch argument plays the benchmark and writes its results to
`Documents/Benchmarks`, which the Files app can see. Commands for simulator and
device: [Benchmark.md](../docs/ios-port/Benchmark.md).

## Native custom save and load

`IOSSaverLoader` uses `UIDocumentPickerViewController` for external game files.
Loads use `NSFileCoordinator` and read the selected security-scoped URL off the
UIKit main thread. Saves export a temporary serialized game and remove it after
success or cancellation; the next launch also removes strictly named abandoned
export directories left by an interrupted picker.

## Platform capability boundary

`IOSGame` enables foreground asynchronous multiplayer through the API v1-only
`IOSMultiplayerV1Transport`, backed by an ephemeral `NSURLSession`. The default
server is `https://uncivserver.xyz`; custom servers must be public HTTPS URLs.
Game and preview downloads pin that validated source URL so later setting
changes cannot reroute an existing game's reads, writes, or authentication.
Server passwords use the existing settings storage
(`secureMultiplayerServerPasswords=false`).

Mod management is enabled through the existing GitHub catalog, URL download,
installation, update, and missing-Mod download flows.
Its Ktor client uses an NSURLSession-backed streaming engine on iOS because
the CIO engine requires JDK APIs unavailable in RoboVM. Ktor continues to
handle redirects and progress. The temporary ZIP receiver uses the same safe
extraction and Mod-folder validation.

Chat, API v2, Dropbox storage, background polling, push notifications, deep
links, LAN multiplayer servers, and default music download stay disabled on iOS.
The Mod Manager can start a temporary local upload server while its receiver is
open. Foreground multiplayer
downloads are cancelled on backgrounding; an in-flight turn PUT gets only a
finite UIKit background-task window and remains explicitly unconfirmed if that
window expires.

## Audio

libGDX's `OALIOSAudio` hands files to iOS: sounds to ObjectAL, music and city
ambience to `AVAudioPlayer`. Neither has a decoder for OGG Vorbis, and
`robovm.xml` links none.

All sounds and music the app ships are therefore there as MP3. The ten that
upstream has as OGG (nine city ambiences and the sound of "We Love The King Day")
have an MP3 beside them, made by `tools/build_ios_sounds.sh`; platforms that can
decode OGG go on using that for city ambience, as it loops without a gap. An OGG
file of a mod that has no MP3 beside it stays silent on iOS. Direct OGG music
loads are still guarded, and other loading failures remain caught.
Background music is bundled as MP3; default music download remains disabled.

## On the owner's iPhone

**Building and signing is CONFIRMED** (25 December 2026, on the owner's Mac). Installing and starting is UNTESTED.

```bash
TEAM=<TEAM ID> scripts/ios-device.sh --ipa       # build, sign and check the signature. Touches no phone
TEAM=<TEAM ID> scripts/ios-device.sh             # the same, then install and start. UNTESTED from there on
```

or by hand:

```bash
# CONFIRMED on 25 December 2026 for the owner's phone: 88 s, 130 MB, `codesign --verify --deep --strict` good
./gradlew :ios:createIPA -Probovm.arch=arm64 -Probovm.archs=arm64 -PiosSkipSigning=false -PteamID=<TEAM ID>
# UNTESTED: also installs and starts it
./gradlew :ios:launchIOSDevice -Probovm.arch=arm64 -Probovm.archs=arm64 -PiosSkipSigning=false -PteamID=<TEAM ID>
```

`iosSkipSigning` is true unless told otherwise, so the flag is needed. How to run the
benchmark there: [Benchmark.md](../docs/ios-port/Benchmark.md#iphone-connected-to-the-mac).

The phone must be connected, unlocked and in Developer Mode.

**The team id is not in this repository and must not get there.** `teamID` in
`robovm.properties` stays empty, and `:ios:verifyIosConfiguration` refuses the
build otherwise. Give it with `-PteamID=...` as above, or once and for all in
`~/.gradle/gradle.properties` in the home folder of the Mac:

```properties
teamID=<TEAM ID>
iosSkipSigning=false
```

(With that, simulator builds need `-PiosSkipSigning=true`, which
`scripts/ios-sim.sh` gives.)

**The team id alone is not enough.** MobiVM cannot ask Apple for anything: it
looks for a provisioning profile that is already on the Mac and fits both
`com.vincentolindo.unciv4ios` and a signing certificate, and takes the team from
that profile. A wildcard development profile managed by Xcode does, and the owner's
Mac has one that includes the phone. Where there is none, have Xcode make one, once:

1. In Xcode, make a new, empty iOS app with exactly the bundle identifier
   `com.vincentolindo.unciv4ios`, under "Signing & Capabilities" choose the team
   and "Automatically manage signing".
2. Run it on the phone, then delete it from the phone. The profile stays in
   `~/Library/Developer/Xcode/UserData/Provisioning Profiles`, one of the two
   folders MobiVM searches.

With a free Apple account a profile is valid for 7 days, then run that app again.
If MobiVM picks the wrong one, name them with `-PiosSignIdentity` and
`-PiosProvisioningProfile`, and the phone with `-Probovm.device.udid`.

Should the last step fail to start the app, as it does for the simulator, install
by hand what it has built (not with `-Probovm.skipLaunch=true`, which made no
`.app` for the simulator):

```bash
xcrun devicectl list devices
xcrun devicectl device install app --device <identifier> ios/build/default/robovm.tmp/UncivIOSPOC.app
xcrun devicectl device process launch --device <identifier> com.vincentolindo.unciv4ios
```

Never treat a simulator or ad-hoc archive result as device-signing evidence.

## Verification boundary

Migration acceptance is recorded by the release orchestrator. Earlier results
from builds with optional native runtime features do not establish default
build behavior. Simulator checks do not establish physical-device or live
multiplayer-server behavior.
