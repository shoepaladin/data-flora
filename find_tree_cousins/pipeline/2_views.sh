#!/bin/bash
# Step 2. Human page views of every English Wikipedia page, one file per month (about 4 to 6 GB each, two at a time).
# Usage: bash 2_views.sh 202602 202605 202608 202611     Needs: curl, lbzip2, awk, about 15 GB of free disk.
set -u; cd "$(dirname "$0")/.."; export W="${WORK:-$PWD/work}/views" A="animal-relations/1.0 (${WIKI_CONTACT:-no contact given})"; mkdir -p "$W"
one(){ m=$1; f="$W/$m.bz2"; [ -s "$W/$m.tsv" ] && return
 for i in 1 2 3 4 5 6; do curl -sS -f -C - -A "$A" -o "$f" "https://dumps.wikimedia.org/other/pageview_complete/monthly/${m:0:4}/${m:0:4}-${m:4}/pageviews-$m-user.bz2" && break; sleep 20; done
 set -o pipefail
 lbzip2 -dc -n 2 "$f" | LC_ALL=C awk '$1=="en.wikipedia"{v[$2]+=$5} END{for(t in v) if(v[t]>=5) print t"\t"v[t]}' > "$W/$m.tmp" && mv "$W/$m.tmp" "$W/$m.tsv" && rm "$f"
 echo "$m $(wc -l < "$W/$m.tsv") pages"; }
export -f one; printf '%s\n' "$@" | xargs -P2 -I{} bash -c 'one {}'
