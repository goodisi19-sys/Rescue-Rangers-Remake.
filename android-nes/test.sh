#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "$0")" && pwd)"
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
sources=()
for file in "$root"/src/org/rescuerangers/expansion/*.java; do
  [[ "$file" == */MainActivity.java ]] || sources+=("$file")
done
javac --release 8 -encoding UTF-8 -d "$work" "${sources[@]}" "$root"/tests/org/rescuerangers/expansion/*.java
for test in ExperimentalRomTest PhysicalInputTest FrontendTest; do
  java -cp "$work" "org.rescuerangers.expansion.$test" "$@"
done
python3 -m unittest discover -s "$root" -p 'test_*.py' -v
