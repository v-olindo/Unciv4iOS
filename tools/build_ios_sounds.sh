#!/usr/bin/env bash
# Makes an mp3 of every ogg in android/assets/sounds, as iOS has no decoder for ogg. Where ogg can be played, it still is.
# To be run after adding or changing one; a test looks for those that are missing. Needs ffmpeg with libmp3lame.
set -euo pipefail
cd "$(dirname "$0")/../android/assets/sounds"
for OGG in *.ogg; do
    ffmpeg -v error -y -i "$OGG" -map 0:a -map_metadata -1 -codec:a libmp3lame -b:a 96k "${OGG%.ogg}.mp3"
done
