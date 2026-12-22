#!/usr/bin/env bash
# Cuts, levels and converts the music that comes with the app from its sources, see docs/ios-port/Sound-sources.md.
# Needs ffmpeg with libmp3lame, and python3. Usage: tools/build_bundled_music.sh <folder with the downloads>
set -euo pipefail
IN="$1"
OUT="$(cd "$(dirname "$0")/.." && pwd)/android/assets/bundledMusic"
# LUFS over the whole track. The game plays music at 60 % (-4.4 dB) of its slider and sounds at 100 %, so with equal sliders the
# loudest quarter second stays just below that of the moment sounds (-20 dB RMS), and the average well below.
LOUDNESS=-21
mkdir -p "$OUT"

# source, "Title - Mood", length, fade out (seconds)
track() {
    local filter="atrim=0:$3,asetpts=PTS-STARTPTS,afade=t=out:st=$(python3 -c "print($3-$4)"):d=$4"
    local measured gain
    measured="$(ffmpeg -hide_banner -nostdin -i "$IN/$1" -map 0:a -af "$filter,ebur128=framelog=quiet" -f null - 2>&1 | awk '$1=="I:" {i=$2} END {print i}')"
    gain="$(python3 -c "print($LOUDNESS - ($measured))")"
    # Only turned down, never compressed. No tags and no cover picture.
    ffmpeg -v error -nostdin -y -i "$IN/$1" -map 0:a -map_metadata -1 -af "$filter,volume=${gain}dB" \
        -ar 44100 -ac 2 -codec:a libmp3lame -b:a 96k "$OUT/$2.mp3"
}

track FantasyOrchestralTheme_1.mp3              "Fantasy Orchestral Theme - Menu"       186   3 &
track harvestseason_2.mp3                       "Harvest Season - Ambient"              210   3 &
track The_Bards_Tale.mp3                        "The Bard's Tale - Ambient"             153   3 &
track elyvilon_-_nimuehs_gift_-_11_quarry_of_the_menhir_carver.mp3 "Quarry of the Menhir Carver - Peace" 214 3 &
track war_theme_0.ogg                           "War Theme - War"                       143   4 &   # of 284, ends in the quiet bridge
track Kings_Feast_0.mp3                         "King's Feast - Golden"                 127   3 &
track Rejoicing_0.mp3                           "Rejoicing - Victory"                   100   2 &
track Lament_of_the_War_-_MP3_Preview_0.mp3     "Laments of the War - Defeat"            99   6 &   # of 228
wait
