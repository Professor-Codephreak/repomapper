#!/usr/bin/env bash
# ingest.sh: ingest the public profile at https://github.com/Professor-Codephreak.
# Writes profile.md (the profile README, verbatim) and profile.json (public account facts), and shows what changed.
# Reads public data only, and writes only into this folder (both files are git-ignored). Needs gh (logged in) and python3.
#   ./ingest.sh          refresh, with a summary of what changed
#   ./ingest.sh --check  exit 1 if the profile moved since the last ingest
set -euo pipefail
D="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO=Professor-Codephreak/Professor-Codephreak
read -r head date < <(gh api "repos/$REPO/commits?per_page=1" --jq '.[0] | .sha + " " + .commit.author.date')
was=$(sed -n '1s/^<!-- ingested from .*@\([0-9a-f]\{40\}\).*/\1/p' "$D/profile.md" 2>/dev/null || true)
if [ "${1:-}" = --check ]; then
  if [ "$head" = "$was" ]; then echo "profile.md is current ($head)"; exit 0; fi
  echo "profile moved: ingested ${was:-never}, GitHub at $head ($date)"; exit 1
fi
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
{ echo "<!-- ingested from github.com/$REPO@$head (committed $date) on $(date -u +%Y-%m-%dT%H:%MZ) by ingest.sh. Verbatim; the live profile wins. -->"
  gh api "repos/$REPO/readme?ref=$head" --jq .content | base64 -d; } > "$tmp/profile.md"
gh api users/Professor-Codephreak --jq '{login,name,bio,company,blog,twitter_username,public_repos,followers,created_at}' \
  | python3 -c 'import json,sys; print(json.dumps(json.load(sys.stdin), indent=2, ensure_ascii=False))' > "$tmp/profile.json"
if [ -f "$D/profile.md" ]; then
  echo "profile: ${was:-none} → $head"
  diff <(tail -n +2 "$D/profile.md") <(tail -n +2 "$tmp/profile.md") | grep '^[<>]' | cut -c1-200 | head -40 || true
else echo "profile: first ingest at $head"; fi
cat "$tmp/profile.md" > "$D/profile.md"; cat "$tmp/profile.json" > "$D/profile.json"
python3 -c 'import json,sys; d=json.load(open(sys.argv[1])); print("account: %s public repos · %s followers · company %s" % (d["public_repos"], d["followers"], d["company"]))' "$D/profile.json"
