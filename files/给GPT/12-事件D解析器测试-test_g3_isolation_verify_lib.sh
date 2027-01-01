#!/bin/bash
# test_g3_isolation_verify_lib.sh — tests for g3_isolation_verify_lib.sh (GPT建议137: at least two classes of tests:
# (1) IPv6 section normal end parses ONLY that section; (2) missing expected separator / unexpected separator order
# fails closed and never reads across sections). Read-only: writes fixtures only under /tmp; touches no Docker,
# network, proxy, isolation state or evidence. Run inside bench-pilot-disposable:
#   wsl.exe -d bench-pilot-disposable -e bash -c 'bash /mnt/d/.../_gateB-helper/test_g3_isolation_verify_lib.sh'
set -u
HERE="$(cd "$(dirname "$0")" && pwd)"
# shellcheck source=/dev/null
. "$HERE/g3_isolation_verify_lib.sh"
EV="${G3_EV:-/mnt/d/desk-top/NVIDIA DGX Spark黑客松/ic27-tmp/g3-r3-20270101}"
REAL="$EV/00-precheck/gateB-pre-s00/isolation-recovery-eventD-20270101T213710/post.txt"
T="$(mktemp -d /tmp/g3-iso-verify-tests.XXXXXX)"
PASS=0; FAIL=0
say(){ echo "$@"; }
ok(){ PASS=$((PASS+1)); say "PASS  $1"; }
bad(){ FAIL=$((FAIL+1)); say "FAIL  $1"; }

# ---------- fixture: normal snapshot layout (same order as snap()) ----------
cat > "$T/normal.txt" <<'EOF'
== post ==
2027-01-01T21:37:10+08:00
-- script sha --
63eac81fe33e59e48a44d4b6318081b828aecccf04263e533b94f7bd99e9dcaa  /root/g2/g1c_apply_isolation.sh
-- rp_filter all/default/eth0/docker0 --
all=0
default=2
eth0=0
docker0=2
-- ip rule show --
100:	from all fwmark 0x1 lookup 100
-- ip route show --
172.18.16.0/20 dev eth0 proto kernel scope link src 172.18.16.100
-- ip route show table 100 --
default via 172.18.16.1 dev eth0
-- ip -6 route show --
fe80::/64 dev eth0 proto kernel metric 256 pref medium
fe80::/64 dev docker0 proto kernel metric 256 linkdown pref medium
-- proxy listen 18080 --
LISTEN 0 5 127.0.0.1:18080 0.0.0.0:* users:(("python3",pid=1442,fd=3))
-- docker engine --
active active active
1000
29.10.2
-- nstat --
TcpExtIPReversePathFilter       57                 0.0
EOF

# ---------- Test A (class 1): normal end -> only the IPv6 section lines, no cross-section data ----------
OUT_A=$(g3_parse_ipv6_section "$T/normal.txt"); RC_A=$?
N_A=$(printf '%s\n' "$OUT_A" | grep -c '^fe80::/64 dev ')
if [ "$RC_A" = "0" ] && [ "$N_A" = "2" ] && ! printf '%s\n' "$OUT_A" | grep -q 'LISTEN\|docker engine\|TcpExt\|rp_filter\|table 100'; then
  ok "A normal-end: rc=0, exactly 2 fe80::/64 lines, no proxy/engine/nstat/rp_filter lines"
else bad "A normal-end: rc=$RC_A lines=$N_A out=[$OUT_A]"; fi

# ---------- Test B (class 2): missing terminating separator (IPv6 section runs to EOF) -> fail-closed ----------
sed '/^-- proxy listen 18080 --$/,$d' "$T/normal.txt" > "$T/missing_term.txt"
OUT_B=$(g3_parse_ipv6_section "$T/missing_term.txt"); RC_B=$?
if [ "$RC_B" = "2" ] && [ "$OUT_B" = "FAIL_CLOSED:missing_terminator" ]; then
  ok "B missing-terminator (EOF): rc=2 FAIL_CLOSED:missing_terminator, no section data printed"
else bad "B missing-terminator: rc=$RC_B out=[$OUT_B]"; fi

# ---------- Test C (class 2): separator order anomaly (IPv6 header before table 100) -> fail-closed ----------
{
  echo "-- ip -6 route show --"
  echo "fe80::/64 dev eth0 proto kernel metric 256 pref medium"
  echo "-- ip route show table 100 --"
  echo "default via 172.18.16.1 dev eth0"
  echo "-- proxy listen 18080 --"
} > "$T/order.txt"
OUT_C=$(g3_parse_ipv6_section "$T/order.txt"); RC_C=$?
if [ "$RC_C" = "2" ] && [ "$OUT_C" = "FAIL_CLOSED:unexpected_order" ]; then
  ok "C order-anomaly (IPv6 before table 100): rc=2 FAIL_CLOSED:unexpected_order, no section data printed"
else bad "C order-anomaly: rc=$RC_C out=[$OUT_C]"; fi

# ---------- Test D (class 2): expected next separator missing (other section header follows) -> fail-closed ----------
sed 's/^-- proxy listen 18080 --$/-- docker engine --/' "$T/normal.txt" > "$T/wrong_term.txt"
OUT_D=$(g3_parse_ipv6_section "$T/wrong_term.txt"); RC_D=$?
if [ "$RC_D" = "2" ] && [ "$OUT_D" = "FAIL_CLOSED:unexpected_terminator" ]; then
  ok "D unexpected-terminator (docker engine header where proxy separator expected): rc=2 FAIL_CLOSED:unexpected_terminator"
else bad "D unexpected-terminator: rc=$RC_D out=[$OUT_D]"; fi

# ---------- Test E (regression of the original event-D bug layout): rp_filter BEFORE IPv6 header -> parses only IPv6 ----------
OUT_E=$(g3_parse_ipv6_section "$T/normal.txt"); RC_E=$?
if [ "$RC_E" = "0" ] && printf '%s\n' "$OUT_E" | grep -q '^fe80::/64 dev eth0' && ! printf '%s\n' "$OUT_E" | grep -q '^-- rp_filter'; then
  ok "E regression (rp_filter before IPv6 header, original bug layout): rc=0, IPv6 section only"
else bad "E regression: rc=$RC_E out=[$OUT_E]"; fi

# ---------- Test F (class 2): IPv6 header missing -> fail-closed ----------
grep -v '^-- ip -6 route show --$' "$T/normal.txt" > "$T/no_hdr.txt"
OUT_F=$(g3_parse_ipv6_section "$T/no_hdr.txt"); RC_F=$?
if [ "$RC_F" = "2" ] && [ "$OUT_F" = "FAIL_CLOSED:missing_header" ]; then
  ok "F missing-header: rc=2 FAIL_CLOSED:missing_header"
else bad "F missing-header: rc=$RC_F out=[$OUT_F]"; fi

# ---------- Test G (class 2): duplicate IPv6 header -> fail-closed ----------
{ cat "$T/normal.txt"; echo "-- ip -6 route show --"; echo "fe80::/64 dev eth0"; } > "$T/dup.txt"
OUT_G=$(g3_parse_ipv6_section "$T/dup.txt"); RC_G=$?
if [ "$RC_G" = "2" ] && [ "$OUT_G" = "FAIL_CLOSED:duplicate_header" ]; then
  ok "G duplicate-header: rc=2 FAIL_CLOSED:duplicate_header"
else bad "G duplicate-header: rc=$RC_G out=[$OUT_G]"; fi

# ---------- Test H (real event-D snapshot, read-only): rc=0, exactly the 2 fe80::/64 lines ----------
if [ -f "$REAL" ]; then
  OUT_H=$(g3_parse_ipv6_section "$REAL"); RC_H=$?
  N_H=$(printf '%s\n' "$OUT_H" | grep -c '^fe80::/64 dev ')
  if [ "$RC_H" = "0" ] && [ "$N_H" = "2" ] && [ "$(printf '%s\n' "$OUT_H" | wc -l)" = "2" ]; then
    ok "H real event-D post.txt: rc=0, exactly 2 lines both fe80::/64 (consistent with verify-recheck 10/10)"
  else bad "H real event-D post.txt: rc=$RC_H lines=$N_H out=[$OUT_H]"; fi
else
  bad "H real event-D post.txt not found at $REAL"
fi

say "----"
say "TESTS_PASS=$PASS TESTS_FAIL=$FAIL TOTAL=$((PASS+FAIL))"
rm -rf "$T"
[ "$FAIL" = "0" ]
