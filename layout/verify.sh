#!/bin/bash
# DRC (parallel table groups) and LVS in the ihp-eda container. usage: verify.sh gds [drc|lvs|all]
set -u; D=$(cd "$(dirname "$0")" && pwd); G=$1; W=${2:-all}; PDK=${PDK_ROOT_IHP:-$HOME/eda/IHP-Open-PDK}
KT=/pdk/ihp-sg13g2/libs.tech/klayout/tech
run() { docker run --rm -v "$PDK":/pdk:ro -v "$D/out":/w -w /w -e PDK_ROOT=/pdk -e PDK=ihp-sg13g2 -e QT_QPA_PLATFORM=offscreen --platform linux/amd64 ihp-kl "$@"; }
if [ "$W" != lvs ]; then run python3 $KT/drc/run_drc.py --path=/w/$G --topcell=da_mzm_driver --run_dir=/w/drc --run_mode=flat --mp=${DRCMP:-4} ${DRCOPT:-} > "$D/out/drc.log" 2>&1 & fi
if [ "$W" != drc ]; then run python3 $KT/lvs/run_lvs.py --layout=/w/$G --netlist=/w/da_mzm_driver.cdl --topcell=da_mzm_driver --run_dir=/w/lvs > "$D/out/lvs.log" 2>&1 & fi
wait
