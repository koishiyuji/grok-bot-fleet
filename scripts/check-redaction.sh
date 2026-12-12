#!/usr/bin/env bash
# check-redaction.sh: generic pre-publish scanner for secrets, PII patterns, and broken links.
# Usage: bash scripts/check-redaction.sh [repo-dir] [--banlist /path/to/private-words.txt]
# Exit: 0 = CLEAN, 1 = hits or broken links, 2 = bad arguments or an incomplete scan (any find, grep or read error).
# Every diagnostic is exactly "file:line: [label]": no matched line text, link target or argument value is printed.
export LC_ALL=C.UTF-8
USAGE="usage: bash scripts/check-redaction.sh [repo-dir] [--banlist /path/to/private-words.txt]"
ROOT="${1:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)}"
BANLIST=""
if [ "$#" -gt 3 ]; then echo "$USAGE"; exit 2; fi
if [ "${2:-}" = "--banlist" ]; then   # a requested banlist that is missing or unreadable fails closed
  BANLIST="${3:-}"
  if [ -z "$BANLIST" ] || [ ! -f "$BANLIST" ] || [ ! -r "$BANLIST" ]; then
    echo "banlist requested but missing or unreadable: refusing to scan"; exit 2
  fi
  BANLIST="$(cd "$(dirname "$BANLIST")" && pwd)/$(basename "$BANLIST")"
elif [ -n "${2:-}" ] || [ -n "${3:-}" ]; then
  echo "$USAGE"; exit 2   # fixed text: an unexpected argument is never echoed
fi
SELF="__NONE__"   # the scanner scans itself too (its patterns are bracket-obfuscated)
cd "$ROOT" 2>/dev/null || { echo "scan root not found: refusing to scan"; exit 2; }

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

# Every diagnostic is exactly "file:line: [label]". No matched text, link target or argument is ever printed,
# so there is no per-line sensitivity decision that could fail. Any find / grep / read error => exit 2.
ERR=0
emit() { echo "$1:$2: [$3]"; }   # file line label

hits=0
FILES=()   # portable loop (bash 3.2 has no mapfile); an incomplete or empty listing never reads as CLEAN
LISTING="$(find . -path ./.git -prune -o -type f ! -path "./$SELF" -print 2>/dev/null)" \
  || { echo "file listing incomplete (find could not traverse every directory): refusing to report CLEAN"; exit 2; }
while IFS= read -r f; do [ -n "$f" ] && FILES+=("$f"); done < <(printf '%s\n' "$LISTING" | sort)
if [ "${#FILES[@]}" -eq 0 ]; then echo "scanned 0 files: refusing to report CLEAN"; exit 2; fi

for f in "${FILES[@]}"; do
  f="${f#./}"
  if [ ! -r "$f" ]; then emit "$f" 0 "unreadable"; hits=$((hits+1)); ERR=1; continue; fi
  grep -Iq . "$f" 2>/dev/null; rc=$?
  if [ "$rc" -gt 1 ]; then emit "$f" 0 "read-error"; hits=$((hits+1)); ERR=1; continue; fi
  if [ "$rc" -ne 0 ] && [ -s "$f" ]; then emit "$f" 0 "binary-file"; hits=$((hits+1)); continue; fi
  for entry in "${PATTERNS[@]}"; do
    label="${entry%%|*}"; re="${entry#*|}"
    out="$(grep -nEi -e "$re" "$f" 2>/dev/null)"; rc=$?
    [ "$rc" -gt 1 ] && ERR=1
    while IFS= read -r line; do
      [ -n "$line" ] || continue
      emit "$f" "${line%%:*}" "$label"
      hits=$((hits+1))
    done <<< "$out"
  done
  if [ -n "$BANLIST" ]; then
    out="$(grep -nFi -f "$BANLIST" "$f" 2>/dev/null)"; rc=$?
    [ "$rc" -gt 1 ] && ERR=1
    while IFS= read -r line; do
      [ -n "$line" ] && { emit "$f" "${line%%:*}" "banlist"; hits=$((hits+1)); }
    done <<< "$out"
  fi
done

# Broken links: every path named *.md, symlinks included (the pattern scan above covers regular files only).
# Output is file:line: [broken-link] only; the link target is never printed.
broken=0
MDS="$(find . -path ./.git -prune -o -name '*.md' -print 2>/dev/null)" \
  || { echo "markdown listing incomplete: refusing to report CLEAN"; exit 2; }
while IFS= read -r md; do
  [ -n "$md" ] || continue
  md="${md#./}"
  if [ -L "$md" ] && [ ! -e "$md" ]; then emit "$md" 0 "broken-link"; broken=$((broken+1)); continue; fi
  if [ ! -r "$md" ]; then emit "$md" 0 "unreadable"; ERR=1; continue; fi
  dir="$(dirname "$md")"
  out="$(grep -noE '\]\([^)]+\)' "$md" 2>/dev/null)"; rc=$?
  [ "$rc" -gt 1 ] && ERR=1
  while IFS= read -r m; do
    [ -n "$m" ] || continue
    ln="${m%%:*}"; target="${m#*:}"; target="${target#??}"; target="${target%?}"   # N:](target) -> target
    t="${target%%#*}"; t="${t%% *}"
    case "$t" in ''|http://*|https://*|mailto:*) continue;; esac
    [ -e "$dir/$t" ] || { emit "$md" "$ln" "broken-link"; broken=$((broken+1)); }
  done <<< "$out"
done < <(printf '%s\n' "$MDS" | sort)

total=$((hits+broken))
echo "---"
echo "scanned ${#FILES[@]} files; pattern hits: $hits; broken links: $broken"
if [ "$ERR" -ne 0 ]; then echo "scan incomplete (a find, grep or read failed): refusing to report CLEAN"; exit 2; fi
if [ "$total" -eq 0 ]; then echo "CLEAN"; exit 0; fi
echo "NOT CLEAN"; exit 1
