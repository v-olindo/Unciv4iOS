#!/usr/bin/env bash
# Cuts the sounds for reward moments from their sources, see docs/ios-port/Sound-sources.md.
# Needs ffmpeg with libmp3lame, and python3. Usage: tools/build_moment_sounds.sh <folder with the downloads>
set -euo pipefail
IN="$1"
OUT="$(cd "$(dirname "$0")/.." && pwd)/android/assets/sounds"

# source, name, start, length, fade out (seconds). Loudest quarter second goes to -20 dB RMS, a little above chimes.mp3, peaks stay below -1.5 dB.
cut() {
    local filter="atrim=$3:$(python3 -c "print($3+$4)"),asetpts=PTS-STARTPTS,afade=t=in:d=0.005,afade=t=out:st=$(python3 -c "print($4-$5)"):d=$5"
    local gain
    gain="$(ffmpeg -v error -i "$IN/$1" -af "$filter" -ac 1 -ar 22050 -f f32le - | python3 -c '
import array, math, sys
a = array.array("f", sys.stdin.buffer.read()); n = 5512
rms = max(math.sqrt(sum(x * x for x in a[i:i + n]) / len(a[i:i + n])) for i in range(0, max(1, len(a) - n // 2), n // 2))
print(-20 - 20 * math.log10(rms))')"
    ffmpeg -v error -y -i "$IN/$1" -map 0:a -map_metadata -1 -af "$filter,volume=${gain}dB,alimiter=limit=0.8:level=false" \
        -ar 44100 -ac 2 -codec:a libmp3lame -b:a 96k "$OUT/$2.mp3"
}

cut fanfare.ogg      momentEra          0    2.6  0.35
cut fanfare.ogg      momentWonder       0    8.3  1.0
cut umplixvic.wav    momentVictory      0    7.0  1.5
cut kistol.ogg       momentDefeat       0    8.0  2.0
cut horn3.ogg        momentWar          0    4.2  1.0
cut horde.wav        momentCityCaptured 0    4.0  0.4
cut "k/OGG/jingles_PIZZA/jingles_PIZZA10.ogg" momentCityFounded 0 0.9 0.1
cut "k/OGG/jingles_STEEL/jingles_STEEL02.ogg" momentGoldenAge   0 1.35 0.15
cut sad.mp3          momentGoldenAgeEnd 0    3.0  0.6
cut "k/OGG/jingles_PIZZA/jingles_PIZZA01.ogg" momentWonderLost  0 1.35 0.15
