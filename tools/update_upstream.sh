#!/usr/bin/env bash
# Puts the files of a ChromaSave tag, unchanged, on the `upstream` branch.
# Usage: tools/update_upstream.sh v1.2.4    Then: git diff main...upstream && git merge upstream
set -euo pipefail

tag="${1:?usage: $0 <ChromaSave tag>}"
root="$(git rev-parse --show-toplevel)"
tmp="$(mktemp -d)"
trap 'git -C "$root" worktree remove --force "$tmp/branch" 2>/dev/null || true; rm -rf "$tmp"' EXIT

git clone -q --depth 1 --branch "$tag" https://github.com/deathstroke-co/ChromaSave "$tmp/chromasave"
git -C "$root" worktree add -q "$tmp/branch" upstream
cp "$tmp"/chromasave/src/chromasave/{core_engine.py,colors.py,config_ui.html} "$tmp/branch/src/k2purge_plugin/"
cp "$tmp/chromasave/klipper_configs/SmartPurge_K2.cfg" "$tmp/branch/klipper/"
cp "$tmp/chromasave/LICENSE" "$tmp/branch/"

commit="$(git -C "$tmp/chromasave" rev-parse --short HEAD)"
git -C "$tmp/branch" add -A
if git -C "$tmp/branch" diff --cached --quiet; then
  echo "upstream already has $tag"
else
  git -C "$tmp/branch" commit -qm "Importa ChromaSave $tag ($commit) sin cambios"
  git -C "$tmp/branch" show --stat --oneline HEAD
fi
