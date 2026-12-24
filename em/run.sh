#!/bin/bash
# run.sh case port [case port ...]  : openEMS runs, sequential
D=$(cd "$(dirname "$0")" && pwd)
while [ $# -gt 1 ]; do docker run --rm -v "$D":/em -w /em -e NT=${NT:-5} -e MF=${MF:-1} -e TAG=${TAG:-} ihp-ems python3 oe.py $1 $2 > "$D/log${TAG:-}_$1_$2.txt" 2>&1; grep -E "cells|Error|error|Speed|finished" "$D/log${TAG:-}_$1_$2.txt" | tail -3; shift 2; done
