#!/bin/sh
# Compiles the net's shaders into nba14_net_spv.h.
cd "$(dirname "$0")" && G=${GLSLANG:-glslangValidator} && O=nba14_net_spv.h && echo '// Made by make.sh.' > $O
one() { $G -V --quiet --vn "$1" $3 "$2" -o /tmp/one.h && grep -v '^#pragma once' /tmp/one.h >> $O; }
one vert_base3 nba14_net.vert -DBASE=3
one vert_base5 nba14_net.vert -DBASE=5
one frag_main nba14_net.frag
one frag_end nba14_net.frag -DEND
one frag_edge nba14_net.frag -DEDGE
one frag_mirror nba14_net.frag -DMIRROR
