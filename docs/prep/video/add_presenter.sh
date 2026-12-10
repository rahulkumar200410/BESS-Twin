#!/bin/sh
# Usage: sh add_presenter.sh presenter.mp4 voice.m4a
# presenter.mp4 = your webcam clip (any length); voice.m4a = your narration (about 2:44).
# Puts the presenter in the top-right corner and uses your narration as the soundtrack.
ffmpeg -y -i BESS-Twin_demo_screen.mp4 -i "$1" -i "$2" -filter_complex \
 "[1:v]scale=300:-2,format=yuv420p[p];[0:v][p]overlay=W-w-16:H-h-100:shortest=0:eof_action=pass[v]" \
 -map "[v]" -map 2:a -c:v libx264 -crf 24 -preset veryfast -c:a aac -b:a 128k -shortest Arthav_BESS_TWIN_NIT_Raipur.mp4
