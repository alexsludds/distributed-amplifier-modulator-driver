#!/bin/bash
# PDK Activ/GatPoly (and optional metal) fill: fill.sh in.gds out.gds [no_metal] [no_topmetal]
D=$(cd "$(dirname "$0")" && pwd); PDK=${PDK_ROOT_IHP:-$HOME/eda/IHP-Open-PDK}; I=$1; O=$2; shift 2; X=""
for o in "$@"; do X="$X -rd $o=1"; done
docker run --rm --platform linux/amd64 -v "$PDK":/pdk:ro -v "$D/out":/w -w /w -e QT_QPA_PLATFORM=offscreen -e PDK_ROOT=/pdk -e PDK=ihp-sg13g2 -e KLAYOUT_PATH=/pdk/ihp-sg13g2/libs.tech/klayout ihp-kl klayout -n sg13g2 -zz -r /pdk/ihp-sg13g2/libs.tech/klayout/tech/scripts/filler.py -rd output_file=/w/$O $X /w/$I
