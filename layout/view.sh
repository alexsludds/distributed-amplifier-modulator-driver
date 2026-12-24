#!/bin/bash
# Open a layout in KLayout with the IHP SG13G2 layer names and colours. usage: layout/view.sh [file.gds]
D="$(cd "$(dirname "$0")" && pwd)"
T="${PDK_ROOT_IHP:-$HOME/eda/IHP-Open-PDK}/ihp-sg13g2/libs.tech/klayout/tech"
G="${1:-$D/out/da_mzm_driver_filled.gds}"
[ -f "$G" ] || { echo "not found: $G" >&2; exit 1; }
G="$(cd "$(dirname "$G")" && pwd)/$(basename "$G")"
open -n -a /Applications/KLayout/klayout.app --args -ne -l "$T/sg13g2.lyp" "$G"
