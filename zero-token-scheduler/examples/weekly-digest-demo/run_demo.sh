#!/usr/bin/env bash
# Offline determinism test: run the collector twice, compare bytes, compare with the committed expected file.
set -eu
cd "$(dirname "$0")"
tmp="$(mktemp -d)"; trap 'rm -rf "$tmp"' EXIT
python3 collect_digest.py fixtures 2026-12-07 > "$tmp/run1.md"
python3 collect_digest.py fixtures 2026-12-07 > "$tmp/run2.md"
cmp "$tmp/run1.md" "$tmp/run2.md" && echo "PASS: two runs are byte-identical"
cmp "$tmp/run1.md" expected/digest_2026-12-07.md && echo "PASS: output matches expected/digest_2026-12-07.md"
# Missing input must be reported as unverified, not guessed.
mkdir "$tmp/empty"
python3 collect_digest.py "$tmp/empty" 2026-12-07 | grep -q "unverified" && echo "PASS: missing inputs are reported as unverified"
sha256sum "$tmp/run1.md" | cut -c1-16 | sed 's/^/digest sha256 prefix: /'
