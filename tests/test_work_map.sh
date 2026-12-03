#!/usr/bin/env bash
# Checks work-map/build.py: valid data builds a white page; bad data and jargon are caught.
set -u
REPO="$(cd "$(dirname "$0")/.." && pwd)"
B="$REPO/skills/work-map/build.py"
T="$(mktemp -d)"; trap 'rm -rf "$T"' EXIT
fail() { echo "FAIL: $*"; echo "$OUT"; exit 1; }

cat > "$T/ok.json" <<'J'
{"title":"Coupons: shoppers can save at checkout","summary":"Shoppers can type a code and see the lower total.",
 "lanes":[{"key":"shop","name":"Checkout"}],
 "phases":[{"id":"a","lane":"shop","date":"2026-11-02","status":"built","title":"Codes take money off","what":"A valid code lowers the total.",
   "proof":"12 tests passed.","ref":"abc1234..def5678","built":[{"plain":"A box for the code","technical":"POST /coupons/apply"}]},
  {"id":"b","lane":"shop","date":"2026-11-03","status":"live","title":"Totals never go below zero","what":"Big codes stop at free.","proof":"Not checked.","deps":[]}]}
J
OUT="$(python3 "$B" "$T/ok.json" "$T/ok.html")"; RC=$?
[ $RC = 0 ] || fail "valid data exit $RC"
echo "$OUT" | grep -q '^lint:' && fail "clean data produced lint"
grep -q -- '--bg:#fff' "$T/ok.html" || fail "page is not white"
grep -q 'prefers-color-scheme: *dark' "$T/ok.html" && fail "page has a dark theme"
grep -q '"technical"' "$T/ok.html" || fail "technical twin missing from data"
grep -qF '[hidden]{display:none!important}' "$T/ok.html" || fail "hidden sections would still show"
grep -q '__DATA__' "$T/ok.html" && fail "data not injected"

cat > "$T/bad.json" <<'J'
{"title":"x","summary":"We refactored the endpoint in src/api/coupons.ts at 5daefb14 via applyCoupon()",
 "lanes":[{"key":"shop","name":"Checkout"}],
 "phases":[{"id":"a","lane":"nope","date":"2 Nov","status":"done","title":"t","what":"w","deps":["zz"]}]}
J
OUT="$(python3 "$B" "$T/bad.json" "$T/bad.html")"; RC=$?
[ $RC = 1 ] || fail "bad data exit $RC, want 1"
[ -e "$T/bad.html" ] && fail "page written despite errors"
for want in "lane 'nope'" "status must be" "date must be" "unknown phase 'zz'" "commit id '5daefb14'" "file path 'src/api/coupons.ts'" "code-like word 'applyCoupon'" "'refactor'" "'endpoint'"; do
  echo "$OUT" | grep -qF "$want" || fail "missing: $want"
done

sed 's/"title":"x"/"title":"x","language":"technical"/; s/"lane":"nope"/"lane":"shop"/; s/"date":"2 Nov"/"date":"2026-11-02"/; s/"status":"done"/"status":"wip"/; s/"deps":\["zz"\]/"deps":[]/' "$T/bad.json" > "$T/tech.json"
OUT="$(python3 "$B" "$T/tech.json" "$T/tech.html")"; RC=$?
[ $RC = 0 ] || fail "technical data exit $RC"
echo "$OUT" | grep -q "^lint:.*endpoint" && fail "technical level linted jargon"
sed 's/"date":"2026-11-03"/"date":"2026-11-01"/' "$T/ok.json" > "$T/order.json"
OUT="$(python3 "$B" "$T/order.json" "$T/order.html")"; RC=$?
[ $RC = 1 ] && echo "$OUT" | grep -q "oldest first" || fail "out-of-order phases not refused"
echo "ok: work-map build"
