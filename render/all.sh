#!/bin/bash
# full-size pictures in render/, small copies for the README in docs/renders/. all.sh [view ...]
cd "$(dirname "$0")/.." || exit 1
[ $# -gt 0 ] || set -- hero output input cell cut hbt
for v in "$@"; do
  nice "${BPY:-$HOME/eda/blender/bin/python}" render/scene.py layout/out/da_mzm_driver.gds "render/$v.png" "$v" 160 2560 2>&1 | grep -E "^rendered|Error"
  sips -s format jpeg -s formatOptions 85 -Z 1600 "render/$v.png" --out "docs/renders/$v.jpg" >/dev/null || exit 1
done
