#!/usr/bin/env bash
# Blender'i SIRAYLA calistirir (2 cekirdek / 2 GB makine: ayni anda iki Blender bellegi bitirir).
# Kullanim: tools/blender/run_blender.sh <betik.py> [betik argumanlari...]
BL="${BLENDER:-$HOME/tools/blender/blender-4.5.17-linux-x64/blender}"
S="$1"; shift
exec flock /tmp/skyirs_blender.lock nice -n 5 "$BL" -b --factory-startup --threads 2 -P "$S" -- "$@"
