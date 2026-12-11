#!/usr/bin/env bash
# check-redaction.sh: generic pre-publish scanner for secrets, PII patterns, and broken links.
# Usage: bash scripts/check-redaction.sh [repo-dir] [--banlist /path/to/private-words.txt]
export LC_ALL=C.UTF-8
ROOT="${1:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)}"
BANLIST=""
if [ "${2:-}" = "--banlist" ] && [ -n "${3:-}" ]; then
  BANLIST="$3"
fi
SELF="__NONE__"   # the scanner scans itself too (its patterns are bracket-obfuscated)
cd "$ROOT" || exit 2

PATTERNS=(
  'email|[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}'
  'phone-intl|\+[0-9]{1,3}[ -]?\(?[0-9]{2,4}\)?[ -][0-9]{3,4}[ -][0-9]{3,4}'
  'uuid|[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}'
  'private-ip|\b10\.[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}\b|\b192\.168\.[0-9]{1,3}\.[0-9]{1,3}\b|\b172\.(1[6-9]|2[0-9]|3[01])\.[0-9]{1,3}\.[0-9]{1,3}\b|\b100\.(6[4-9]|[7-9][0-9]|1[01][0-9]|12[0-7])\.[0-9]{1,3}\.[0-9]{1,3}\b'
  'secret-token|sk-[A-Za-z0-9]{16,}|ghp_[A-Za-z0-9]{20,}|github_pa[t]_|gho_[A-Za-z0-9]{20,}|xox[abprs]-|AKIA[0-9A-Z]{16}|AIza[0-9A-Za-z_-]{30,}|eyJ[A-Za-z0-9_-]{20,}\.'
  'private-key|-----BEGIN [A-Z ]*PRIVATE KEY'
  'secret-assign|(password|passwd|secret|api[_-]?key|token)[a-z_]*[[:space:]]*[:=][[:space:]]*["'"'"']?[A-Za-z0-9/+_-]{8,}'
  'local-host|\.ts\.net|\.loca[l]\b'
  'local-path|/User[s]/|C:\\User[s]|AppDat[a]'
)

hits=0
mapfile -t FILES < <(find . -type f ! -path './.git/*' ! -path "./$SELF" | sort)

for f in "${FILES[@]}"; do
  f="${f#./}"
  if ! grep -Iq . "$f" 2>/dev/null && [ -s "$f" ]; then
    echo "$f:0: [binary-file] binary files are not allowed"; hits=$((hits+1)); continue
  fi
  for entry in "${PATTERNS[@]}"; do
    label="${entry%%|*}"; re="${entry#*|}"
    while IFS= read -r line; do
      [ -n "$line" ] && { echo "$f:${line%%:*}: [$label] ${line#*:}"; hits=$((hits+1)); }
    done < <(grep -nEi -e "$re" "$f" 2>/dev/null)
  done
  if [ -n "$BANLIST" ] && [ -f "$BANLIST" ]; then
    while IFS= read -r line; do
      [ -n "$line" ] && { echo "$f:${line%%:*}: [banlist] ${line#*:}"; hits=$((hits+1)); }
    done < <(grep -nFi -f "$BANLIST" "$f" 2>/dev/null)
  fi
done

broken=0
while IFS= read -r md; do
  md="${md#./}"; dir="$(dirname "$md")"
  while IFS=: read -r ln target; do
    t="${target%%#*}"; t="${t%% *}"
    case "$t" in ''|http://*|https://*|mailto:*) continue;; esac
    [ -e "$dir/$t" ] || { echo "$md:$ln: [broken-link] $target"; broken=$((broken+1)); }
  done < <(grep -noE '\]\([^)]+\)' "$md" | sed -E 's/^([0-9]+):\]\((.*)\)$/\1:\2/')
done < <(find . -name '*.md' ! -path './.git/*' | sort)

total=$((hits+broken))
echo "---"
echo "scanned ${#FILES[@]} files; pattern hits: $hits; broken links: $broken"
if [ "$total" -eq 0 ]; then echo "CLEAN"; exit 0; fi
echo "NOT CLEAN"; exit 1
