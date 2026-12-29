#!/bin/sh
# Real instruments for the score: sh samples.sh FOLDER (about 230 MB, kept out of the repository).
# Versilian Community recordings, released under CC0 1.0 (public domain): github.com/sgossner/VSCO-2-CE and github.com/sgossner/VCSL
set -e
mkdir -p "$1"; cd "$1"
get() { # repository, folder name here, pattern
  curl -fsS "https://api.github.com/repos/sgossner/$1/git/trees/master?recursive=1" -o "$1.json"
  python3 -I -c '
import json, re, sys, urllib.parse
repo, *pairs = sys.argv[1:]
for f in json.load(open(repo + ".json"))["tree"]:
    for group, pattern in zip(pairs[::2], pairs[1::2]):
        if f["type"] == "blob" and re.search(pattern, f["path"]):
            print("url = \"https://raw.githubusercontent.com/sgossner/%s/master/%s\"\noutput = \"%s/%s\"" % (repo, urllib.parse.quote(f["path"]), group, f["path"].split("/")[-1]))
' "$@" > "$1.list"
  curl -fsS --retry 3 --create-dirs --parallel --parallel-max 8 -K "$1.list"
  curl -fsS "https://raw.githubusercontent.com/sgossner/$1/master/LICENSE" -o "$1-LICENSE"
}
get VSCO-2-CE \
  cello '^Strings/Cello Section/susvib/.*_v1_1\.wav$' viola '^Strings/Viola Section/susvib/.*_v1_1\.wav$' violin '^Strings/Violin Section/susVib/.*_v1\.wav$' \
  vspic '^Strings/Violin Section/Spic/.*_v2_rr1\.wav$' cspic '^Strings/Cello Section/spic/.*_v2_RR1\.wav$' \
  bass '^Strings/Solo Contrabass/SusVib/.*_(D1|A1|E1|G#1|C#2)_v1_rr1\.wav$' cym 'susp_hit_softmall_(roll2_cresc|ff|roll4_fff_long)\.wav$'
get VCSL \
  piano '^Chordophones/Zithers/Upright Piano, Knight/Sustains/Player_vl2_rr1_(A0|A1|A2|A3|A4|C#1|C#2|C#3|C#4|C#5|D#1|D#2|D#3|D#4|D#5|F2|F3|F4|G1|G2|G3)\.wav$' \
  glock 'Glockenspiel/glock_soft_.*\.wav$' bdrum 'Bass Drum 1/.*_(v3|v7)_rr1_Sum\.wav$' timp 'Timpani 1/Hit/.*_v4_rr1_Sum\.wav$'
