#!/bin/bash
# g3_isolation_verify_lib.sh — bounded, fail-closed snapshot-section parser for G3 isolation verification.
# Tool fix required by GPT建议137 (event-D verify-script bug): the old awk stop pattern (`-- rp_filter`) appears
# BEFORE the IPv6 section in the event-D snapshot layout, so the IPv6 extraction ran past its end -> false
# `ipv6-non-link-local` and `ten_items_pass=false` in the original isolation-recovery-event-D.json (kept unchanged;
# never rewritten to true). This library is the fixed parser used by the helper from now on.
# Contract (fail-closed; never returns cross-section data):
#   g3_parse_ipv6_section <snapshot-file>
#     rc=0  -> stdout = ONLY the lines of the `-- ip -6 route show --` section (between that header and the expected
#              terminating separator `-- proxy listen 18080 --`)
#     rc=2  -> stdout = a single line `FAIL_CLOSED:<reason>`; NO section data is printed (section lines are buffered
#              and only emitted after all boundary checks have passed)
#   checks:
#     - `-- ip route show table 100 --` must be seen before the IPv6 header (else unexpected_order)
#     - IPv6 header `-- ip -6 route show --` exactly once (missing_header / duplicate_header)
#     - the section must be terminated by the expected next separator `-- proxy listen 18080 --`
#       (EOF -> missing_terminator; any other `-- ` header -> unexpected_terminator)
#   Snapshot layout written by wsl_isolation_recovery_eventD.sh snap():
#     script sha, rp_filter, ip rule, ip route, table 100, ip -6 route, proxy listen 18080, docker engine, nstat.
g3_parse_ipv6_section() {
  local file="$1"
  awk '
    function fail(reason) { print "FAIL_CLOSED:" reason; bad = 1; exit 2 }
    BEGIN {
      hdr = "-- ip -6 route show --"
      t100 = "-- ip route show table 100 --"
      term = "-- proxy listen 18080 --"
      seen_hdr = 0; seen_t100 = 0; in_sec = 0; done = 0; buf = ""
    }
    {
      if (!seen_hdr && $0 == hdr) {
        if (!seen_t100) fail("unexpected_order")
        seen_hdr = 1; in_sec = 1; next
      }
      if (seen_hdr && !done) {
        if ($0 == term) { done = 1; in_sec = 0; next }
        if ($0 == hdr) fail("duplicate_header")
        if ($0 ~ /^-- /) fail("unexpected_terminator")
        if (in_sec) buf = buf $0 "\n"
        next
      }
      if (!seen_hdr && $0 == t100) seen_t100 = 1
      if (done && $0 == hdr) fail("duplicate_header")
    }
    END {
      if (bad) exit 2
      if (!seen_hdr) fail("missing_header")
      if (!done) fail("missing_terminator")
      printf "%s", buf
    }
  ' "$file"
  return $?
}
