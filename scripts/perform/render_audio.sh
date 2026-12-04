#!/bin/sh
# Render a MIDI file to MP3 with FluidSynth and a piano SoundFont.
# Usage: render_audio.sh piece.mid out.mp3 [soundfont.sf2]
# The default SoundFont is FluidR3 (Debian package fluid-soundfont-gm).
# For the Salamander Grand Piano, get the SF2 from
# https://freepats.zenvoid.org/Piano/acoustic-grand-piano.html
set -eu
mid=$1
out=$2
sf=${3:-/usr/share/sounds/sf2/FluidR3_GM.sf2}
wav=$(mktemp --suffix=.wav)
trap 'rm -f "$wav"' EXIT
fluidsynth -ni -q -g 0.5 -r 44100 -R 1 -F "$wav" "$sf" "$mid"
ffmpeg -loglevel error -y -i "$wav" -af "loudnorm=I=-18:TP=-1.5" -ar 44100 -codec:a libmp3lame -q:a 2 "$out"
