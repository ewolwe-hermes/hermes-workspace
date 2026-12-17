#!/usr/bin/env bash
# Skyirs Godot testleri (headless). Kullanim: GODOT=/yol/godot ./run_tests.sh
G="${GODOT:-godot}"
cd "$(dirname "$0")" || exit 1
"$G" --headless --path . --import >/dev/null 2>&1
rc=0
for t in t_core t_game t_flow t_layout t_ui; do
  out=$(timeout 250 "$G" --headless --path . "res://tests/$t.tscn" 2>&1 | grep -E "^\[FAIL\]|SCRIPT ERROR|gecti")
  echo "$out"
  echo "$out" | grep -q " 0 kaldi" || rc=1
done
exit $rc
