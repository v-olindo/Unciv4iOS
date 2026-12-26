# Unciv4iOS

A fork of Unciv (Kotlin, libGDX 1.14.2) ported to iPhone/iPad with MobiVM/RoboVM 2.3.26 and the MetalANGLE backend.
Goal: a beautiful, Civ-like experience on iPhone, built on Unciv's architecture.

## Where things are

- `core/` game logic and all UI (Scene2D). `desktop/`, `android/`, `ios/` are launchers. `ios-backend/` repackages the libGDX iOS backend.
- `android/assets/` is the shared asset folder for every platform. Images are packed into atlases at build time.
- `docs/ios-port/UI-UX-audit.md` is the numbered list of UI/UX problems and fixes. Refer to items by number.
- `docs/ios-port/3D-architecture.md` (once it exists) describes the 3D map renderer.
- World map rendering: `core/src/com/unciv/ui/screens/worldscreen/worldmap/` and `core/src/com/unciv/ui/components/tilegroups/`.

## Build, test, look

```bash
./gradlew --console=plain :desktop:classes        # compile
./gradlew --console=plain :tests:test             # unit tests (must stay green)
./gradlew --no-configuration-cache :ios:verifyRoboVmApiCompatibility   # static iOS gate, runs on Linux
scripts/ui-sim.sh start                           # headless desktop window shaped like the owner's iPhone 16 Pro (Xvfb); `start portrait`, `start 16` for an iPhone 16
scripts/ui-sim.sh shot /path/out.png              # screenshot; also click/drag/scroll/type/key/stop
```

There is no Mac here: the real iOS build and device runs are done by the owner. Everything must be checked in the
sim, and screenshots are the evidence. Look at your own screenshots before claiming a visual change works.

## Rules for code that ships to iOS (everything in `core/`)

- Java 8 class-file and API ceiling; no `kotlin-reflect`; no JDK APIs missing from RoboVM. The gate above checks this.
- Classes reached only by reflection (libGDX Json) must stay force-linked; see `ios/robovm.xml`.
- OpenGL ES 3.0 at most, via MetalANGLE. Shaders must be GLSL ES (`#ifdef GL_ES precision ...`), and must also run
  on desktop GL for the sim. No geometry/compute shaders, no desktop-only extensions.
- Phones: watch draw calls, texture memory and battery. Rendering is on-demand by default (`continuousRendering = false`).
- Touch first: no hover-only affordances, targets at least 44pt, respect safe-area insets.

## Product rules

- Keep the upstream 2D renderer and mod support working. New looks are additive and switchable in settings.
- This is the owner's personal, never-sold build. Art must be original or openly licensed with credit in
  `docs/Credits.md`; non-commercial licences (e.g. 5Hex, CC BY-NC-SA) are fine.
  Never copy Civilization art, models, music or leader renders.
- Terrain look: seamless, blended, no hard hex outlines; show the grid only on demand (moving units, lenses).
- 3D unit models are original and faithful to the real-world unit for its era and nation. Lookup falls back
  unit+nation → unit+culture style → generic unit (same idea as `TileSetStrings.getUnitImageLocation`).
- Keep diffs focused so upstream merges stay possible; prefer new files over rewriting upstream ones.

## Git

- Integration branch: `claude/amazing-dirac-d5ynip`. Work happens on per-task branches cut from it; the orchestrator session reviews and merges.
- Do not open pull requests unless asked. Do not commit `android/assets/GameSettings.json` or screenshots outside `docs/`.
