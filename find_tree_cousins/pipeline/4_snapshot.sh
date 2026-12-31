#!/bin/bash
# Step 4. Stream the full English Wikipedia snapshot (about 25 GB, 71 parts, roughly 75 minutes) and keep only shortlisted articles and classification pages.
# Usage: bash 4_snapshot.sh 20261201     Resumable. Needs: curl, lbzip2, python3, a few GB of free disk.
set -u; cd "$(dirname "$0")"; export HERE="$PWD" D="${WORK:-$PWD/../work}/snapshot" U="https://dumps.wikimedia.org/enwiki/$1" A="animal-relations/1.0 (${WIKI_CONTACT:-no contact given})"; mkdir -p "$D"
one(){ f="$D/$1"; [ -s "$f.ok" ] && return; for i in 1 2 3 4 5; do curl -sS -f -C - -A "$A" -o "$f" "$U/$1" && break; sleep 15; done
 set -o pipefail; lbzip2 -dc -n 2 "$f" | python3 "$HERE/snapshot_filter.py" "$f.tmp" && mv "$f.tmp" "$f.jl" && echo ok > "$f.ok"; rm -f "$f"; }
export -f one
curl -s -A "$A" "$U/" | grep -o 'enwiki-[0-9]*-pages-articles[0-9]*.xml-p[0-9p]*.bz2' | sort -u | head -n "${PARTS:-999}" | xargs -P2 -I{} bash -c 'one {}'
python3 "$HERE/snapshot_extract.py" && python3 "$HERE/4b_missing.py"
