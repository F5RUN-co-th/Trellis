#!/bin/sh
B=/home/dev-ai/trellis-test; O=$B/probe_a5_7fe74e6; P="nice -n 19 $B/python/bin/python3.11 -I -B"; cd $O
GIT_TERMINAL_PROMPT=0 GIT_CONFIG_GLOBAL=/dev/null git clone -q --depth 1 --single-branch -b a4-rg14 https://github.com/F5RUN-co-th/Trellis.git full; git -C full rev-parse HEAD
ln -s "$B/run_d54e50e/repo/D:" "full/D:"; $P mk_a5.py || exit 1
setsid nohup $P -u a5b.py > a5.out 2>&1 < /dev/null &
