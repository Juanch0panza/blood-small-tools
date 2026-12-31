#!/usr/bin/env bash
# Builds the three tools with Blood and runs every test on both versions. Installs nothing, needs no network.
set -euo pipefail
cd "$(dirname "$0")"; export BLOOD_OFFLINE=1
blood="${BLOOD:-$HOME/.blood/toolchains/v0.0.26/blood}"; [ -x "$blood" ] || blood=blood
have=$("$blood" --version 2>/dev/null || echo none)
case "$have" in "blood 0.0.26 "*) ;; *) echo "These tools were made with Blood 0.0.26 and you have: $have. Blood changes fast, so they may not build. The .py versions work either way." >&2;; esac
for t in squeeze notebook news; do
  echo "== $t"; ( cd "$t"; "$blood" build --offline --opt 3 -o "$t"; echo "Blood:"; python3 test.py "./$t" | tail -1; echo "Python:"; python3 test.py python3 "$t.py" | tail -1 )
done
echo "== do both versions agree on made-up input?"
( cd squeeze; python3 ../checks/compare_squeeze.py 100 1 ); ( cd notebook; python3 ../checks/compare_notebook.py 10 1 ); ( cd news; python3 ../checks/compare_news.py 30 1 )
