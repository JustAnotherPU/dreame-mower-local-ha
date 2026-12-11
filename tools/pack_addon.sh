#!/bin/bash
# Builds dist/mower_local.tar.gz: the add-on folder with mower_local/ copied in, ready for a local install
# (unpack it into Home Assistant's /addons folder, then Add-on store > menu > Check for updates).
# Run from the repository root. addon/mower_local/ and dist/ are rebuilt each time; caches and tests are left out.
set -euo pipefail

if [ ! -f repository.yaml ] || [ ! -f mower_local/__init__.py ] || [ ! -f addon/config.yaml ]; then
    echo "pack_addon.sh: run this from the repository root" >&2
    exit 1
fi

root=$(pwd -P)
copy="$root/addon/mower_local"
dist="$root/dist"
for p in "$copy" "$dist"; do
    case "$p" in
        "$root"/addon/mower_local | "$root"/dist) ;;
        *) echo "pack_addon.sh: refusing to touch $p" >&2; exit 1 ;;
    esac
done

export COPYFILE_DISABLE=1  # macOS: no ._* AppleDouble files in the copy or the archive
rm -rf "$copy" "$dist"
mkdir -p "$copy" "$dist"
rsync -r --exclude '__pycache__/' --exclude '*.pyc' --exclude '._*' --exclude '.DS_Store' mower_local/ "$copy/"

stage=$(mktemp -d)
trap 'rm -rf "$stage"' EXIT
mkdir "$stage/mower_local"
rsync -r --exclude '._*' --exclude '.DS_Store' addon/ "$stage/mower_local/"
tar -czf "$dist/mower_local.tar.gz" -C "$stage" mower_local
echo "pack_addon.sh: wrote dist/mower_local.tar.gz"
