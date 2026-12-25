#!/bin/sh
# Copies the latest manifest from GitHub into TwintailLauncher. Run it with the launcher closed.
set -eu
if pgrep -f '^([^ ]*/)?twintaillauncher( |$)' >/dev/null; then echo "Close TwintailLauncher first." >&2; exit 1; fi
data="${XDG_DATA_HOME:-$HOME/.local/share}/twintaillauncher"
dir="$data/manifests/TwintailTeam/game-manifests"
tmp=$(mktemp)
trap 'rm -f "$tmp"' EXIT
curl -fsSL https://raw.githubusercontent.com/FranCasado207/yaku-twintail-repo/main/gf2e_global.json -o "$tmp"
python3 -c 'import json,sys; json.load(open(sys.argv[1]))' "$tmp"
cp "$tmp" "$dir/gf2e_global.json"
grep -q '"gf2e_global.json"' "$dir/repository.json" ||
    sed -i 's/"stellasora_global.json"/"stellasora_global.json", "gf2e_global.json"/' "$dir/repository.json"
grep -q '"gf2e_global.json"' "$dir/repository.json" || { echo "Could not add the game to repository.json" >&2; exit 1; }
# An installed game keeps its own copy of the artwork in the launcher database.
python3 - "$data/storage.db" "$tmp" <<'PY'
import json, sqlite3, sys
assets = json.load(open(sys.argv[2], encoding="utf-8"))["assets"]
with sqlite3.connect(sys.argv[1]) as db:
    db.execute(
        "UPDATE install SET game_icon = ?, game_background = ? "
        "WHERE manifest_id IN (SELECT id FROM manifest WHERE filename = 'gf2e_global.json')",
        (assets["game_icon"], assets["game_background"]))
PY
echo "Girls' Frontline 2 manifest is up to date."
