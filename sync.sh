#!/bin/sh
# Copies the latest manifest from GitHub into TwintailLauncher. Run it with the launcher closed.
set -eu
dir="${XDG_DATA_HOME:-$HOME/.local/share}/twintaillauncher/manifests/TwintailTeam/game-manifests"
tmp=$(mktemp)
trap 'rm -f "$tmp"' EXIT
curl -fsSL https://raw.githubusercontent.com/FranCasado207/yaku-twintail-repo/main/gf2e_global.json -o "$tmp"
python3 -c 'import json,sys; json.load(open(sys.argv[1]))' "$tmp"
cp "$tmp" "$dir/gf2e_global.json"
grep -q '"gf2e_global.json"' "$dir/repository.json" ||
    sed -i 's/"stellasora_global.json"/"stellasora_global.json", "gf2e_global.json"/' "$dir/repository.json"
grep -q '"gf2e_global.json"' "$dir/repository.json" || { echo "Could not add the game to repository.json" >&2; exit 1; }
echo "Girls' Frontline 2 manifest is up to date."
