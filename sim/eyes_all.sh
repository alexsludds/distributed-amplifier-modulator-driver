#!/bin/bash
cd "$(dirname "$0")"
for n in nrz53 nrz106 pam53 pam106; do python3 eyes.py run $n > /tmp/eyes_$n.log 2>&1 & done
wait
cat /tmp/eyes_*.log
