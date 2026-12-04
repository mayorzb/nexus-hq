#!/usr/bin/env bash
# Retention for the 24h archive (eval-4 Phase 0): the blobs never enter git.
# Each run's new files (candles24/YYYYMM/*.json.gz, git-ignored) are packed into ONE deterministic tarball and
# uploaded to the GitHub Release "candles24-YYYY-MM" (no --clobber: an existing asset name fails loudly, so an
# archive is never replaced). candles24/assets.csv (append-only, in git) maps every file to its asset + sha256.
# Local blobs are deleted only after the upload succeeded and the asset is listed by the release.
# Retention: release assets are kept indefinitely; eval-2 candles in data_v15/candles are immutable eval-2 records
# and stay where they are until eval-2 is formally closed.
set -euo pipefail
cd "$(dirname "$0")/.."
mapfile -t files < <(cd candles24 2>/dev/null && find . -mindepth 2 -name '*.json.gz' | sed 's|^\./||' | sort)
[ "${#files[@]}" -gt 0 ] || { echo "No new 24h candle files to archive."; exit 0; }
tag="candles24-$(date -u +%Y-%m)"
asset="candles24-${GITHUB_RUN_ID:-local}-$(date -u +%Y%m%dT%H%M%S).tar.gz"
out="${RUNNER_TEMP:-/tmp}/$asset"
tar --sort=name --mtime=@0 --owner=0 --group=0 --numeric-owner -czf "$out" -C candles24 "${files[@]}"
sha="$(sha256sum "$out" | cut -d' ' -f1)"
if [ "${NEXUS_NO_UPLOAD:-0}" != "1" ]; then
  gh release view "$tag" >/dev/null 2>&1 || gh release create "$tag" --title "$tag" \
      --notes "Nexus 24h 1-minute candle archive (write-once). Index: candles24/manifest.csv and candles24/assets.csv"
  gh release upload "$tag" "$out"
  gh release view "$tag" --json assets --jq '.assets[].name' | grep -qx "$asset" \
      || { echo "::error::asset $asset not listed after upload; local files kept"; exit 1; }
fi
[ -f candles24/assets.csv ] || echo "file,release,asset,asset_sha256" > candles24/assets.csv
for f in "${files[@]}"; do echo "$f,$tag,$asset,$sha" >> candles24/assets.csv; done
[ "${NEXUS_NO_UPLOAD:-0}" = "1" ] || (cd candles24 && rm -f -- "${files[@]}")
echo "Archived ${#files[@]} files to $tag/$asset ($sha)"
