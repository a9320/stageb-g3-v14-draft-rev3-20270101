#!/bin/bash
# GPT136 Phase A: ONE-TIME isolation recovery (event D). Run ONLY inside bench-pilot-disposable:
#   wsl.exe -d bench-pilot-disposable -e bash -c 'export PROBE_PRECOND_FILE=/mnt/d/...; bash /mnt/d/.../wsl_isolation_recovery_eventD.sh'
# Pre: Windows-side wsl -l -v (fresh <=180 s) shows Ubuntu-24.04 + docker-desktop Stopped, bench-pilot Running; script SHA == bound.
# Post: verify rp_filter all=0 eth0=0; main no default; table 100 correct; IPv6 link-local only; rule 100 fwmark 0x1; SO_MARK allowlist OK;
#       TcpExtIPReversePathFilter no abnormal growth; proxy listening 127.0.0.1:18080. Any failure -> stop, BLOCKED_ENV, NO second run.
# POST-EVENT-D TOOL FIX (GPT建议137): the IPv6 section is now parsed by g3_isolation_verify_lib.sh
# (bounded + fail-closed: expected next separator `-- proxy listen 18080 --`, header order checked; never cross-section).
# The old awk stop pattern (`-- rp_filter`) was wrong for the event-D snapshot layout (rp_filter precedes the IPv6
# section) and produced a false `ipv6-non-link-local`. Event D evidence and the original
# isolation-recovery-event-D.json (ten_items_pass=false) are kept unchanged; this script is NOT re-run
# (event-D authorization consumed).
set -u
. "$(dirname "$0")/g3_isolation_verify_lib.sh"
EV="/mnt/d/desk-top/NVIDIA DGX Spark黑客松/ic27-tmp/g3-r3-20270101"
OUT="$EV/00-precheck/gateB-pre-s00/isolation-recovery-eventD-$(date +%Y%m%dT%H%M%S)"; mkdir -p "$OUT"
S=/root/g2/g1c_apply_isolation.sh
EXP=63eac81fe33e59e48a44d4b6318081b828aecccf04263e533b94f7bd99e9dcaa
echo "== isolation recovery EVENT D (GPT136 Phase A; one-time) =="; date -Iseconds; echo "out=$OUT"
hostname; uptime
# ---- precondition: distro states (Windows-side capture, fresh) ----
if [ -n "${PROBE_PRECOND_FILE:-}" ] && [ -f "$PROBE_PRECOND_FILE" ]; then
  AGE=$(( $(date +%s) - $(stat -c %Y "$PROBE_PRECOND_FILE") ))
  { echo "(source: Windows-side wsl.exe -l -v; age=${AGE}s at $(date -Iseconds))"; cat "$PROBE_PRECOND_FILE"; } > "$OUT/wsl-distro-states.txt"
  if [ "$AGE" -gt 180 ]; then echo "PRECONDITION_FAIL stale age=${AGE}s -> ABORT"; echo "RESULT=ABORT_PRECOND_STALE"; echo "OUT=$OUT"; exit 5; fi
else
  echo "PRECONDITION_FAIL no Windows-side distro-state file -> ABORT"; echo "RESULT=ABORT_NO_PRECOND_FILE"; echo "OUT=$OUT"; exit 5
fi
DIST_OK=1
grep -E '^\s*\*?\s*Ubuntu-24\.04\s' "$OUT/wsl-distro-states.txt" | grep -q 'Stopped' || DIST_OK=0
grep -E '^\s*\*?\s*docker-desktop\s' "$OUT/wsl-distro-states.txt" | grep -q 'Stopped' || DIST_OK=0
grep -E '^\s*\*?\s*bench-pilot-disposable\s' "$OUT/wsl-distro-states.txt" | grep -q 'Running' || DIST_OK=0
echo "distro_states_ok=$DIST_OK"
[ "$DIST_OK" = "1" ] || { echo "PRECONDITION_FAIL distro states -> ABORT (no action)"; echo "RESULT=ABORT_DISTRO_STATE"; echo "OUT=$OUT"; exit 3; }
# ---- precondition: script SHA ----
SHA=$(sha256sum "$S" | awk '{print $1}')
echo "script_sha=$SHA"; echo "expected=$EXP"
[ "$SHA" = "$EXP" ] || { echo "PRECONDITION_FAIL sha mismatch -> ABORT (no action)"; echo "RESULT=ABORT_SHA_MISMATCH"; echo "OUT=$OUT"; exit 4; }
snap(){
  { echo "== $1 =="; date -Iseconds
    echo "-- script sha --"; sha256sum "$S"
    echo "-- rp_filter all/default/eth0/docker0 --"; for i in all default eth0 docker0; do printf '%s=%s\n' "$i" "$(cat /proc/sys/net/ipv4/conf/$i/rp_filter 2>&1)"; done
    echo "-- ip rule show --"; ip rule show
    echo "-- ip route show --"; ip route show
    echo "-- ip route show table 100 --"; ip route show table 100
    echo "-- ip -6 route show --"; ip -6 route show
    echo "-- proxy listen 18080 --"; ss -lntp 2>/dev/null | grep 18080 || echo NO_LISTEN_18080
    echo "-- docker engine --"; systemctl is-active docker.service docker.socket containerd.service | tr '\n' ' '; echo; pidof dockerd || echo NO_DOCKERD; docker version --format '{{.Server.Version}}' 2>&1 | head -1
    echo "-- nstat --"; nstat -az 2>/dev/null | grep -E '^TcpExtIPReversePathFilter'
  } > "$OUT/$1.txt" 2>&1
}
snap pre
echo "== EXECUTE once: bash $S =="
bash "$S"; RC=$?
echo "apply_rc=$RC" | tee "$OUT/apply_rc.txt"
snap post
V=1; R=""
grep -q "^63eac81fe33e59e48a44d4b6318081b828aecccf04263e533b94f7bd99e9dcaa  /root/g2/g1c_apply_isolation.sh$" "$OUT/post.txt" || { V=0; R="$R script-sha;"; }
grep -q "100:.*from all fwmark 0x1 lookup 100" "$OUT/post.txt" || { V=0; R="$R rule100-fwmark;"; }
awk '/-- ip route show --/{f=1;next}/-- ip route show table 100 --/{f=0}f' "$OUT/post.txt" | grep -q "^default" && { V=0; R="$R main-has-default;"; }
awk '/-- ip route show table 100 --/{f=1;next}/-- ip -6 route show --/{f=0}f' "$OUT/post.txt" | grep -q "default via 172.18.16.1" || { V=0; R="$R table100-default;"; }
IPV6_SEC=$(g3_parse_ipv6_section "$OUT/post.txt"); IPV6_RC=$?
if [ "$IPV6_RC" -ne 0 ]; then
  V=0; R="$R ipv6-parse-fail-closed($(printf '%s' "$IPV6_SEC" | head -1));"
elif printf '%s\n' "$IPV6_SEC" | grep -qv '^fe80::/64'; then
  V=0; R="$R ipv6-non-link-local;"
fi
RA=$(cat /proc/sys/net/ipv4/conf/all/rp_filter); RE0=$(cat /proc/sys/net/ipv4/conf/eth0/rp_filter)
[ "$RA" = "0" ] || { V=0; R="$R rp_filter_all=$RA;"; }
[ "$RE0" = "0" ] || { V=0; R="$R rp_filter_eth0=$RE0;"; }
grep -q "127.0.0.1:18080" "$OUT/post.txt" || { V=0; R="$R proxy-listen;"; }
echo "ten_items=$V reasons:${R:-none}" | tee "$OUT/verify.txt"
# ---- SO_MARK allowlist connectivity + nstat growth ----
python3 - "$OUT/connectivity-post-recovery.txt" <<'PY'
import socket, time, subprocess, sys
out = open(sys.argv[1], "w", encoding="utf-8")
def nstat():
    r = subprocess.run(["nstat", "-az"], capture_output=True, text=True).stdout
    return [l for l in r.splitlines() if l.startswith("TcpExtIPReversePathFilter")]
b = nstat(); out.write("== SO_MARK 0x1 allowlist connectivity (post event D) ==\n%s\nnstat_before: %s\n" % (time.strftime("%Y-%m-%dT%H:%M:%S%z"), b))
for host in ("pypi.org", "download.docker.com", "cdn.alpinelinux.org", "archive.ubuntu.com"):
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM); s.setsockopt(socket.SOL_SOCKET, socket.SO_MARK, 1); s.settimeout(10)
    try: ip = subprocess.run(["getent", "hosts", host], capture_output=True, text=True).stdout.split()[0]
    except Exception: out.write("%s RESOLVE_FAIL\n" % host); s.close(); continue
    t = time.time()
    try: s.connect((ip, 443)); out.write("%s %s TCP_CONNECT_OK %.2fs\n" % (host, ip, time.time() - t))
    except Exception as e: out.write("%s %s TCP_CONNECT_FAIL %r %.2fs\n" % (host, ip, e, time.time() - t))
    finally: s.close()
a = nstat(); out.write("nstat_after: %s\n" % a)
ss = subprocess.run(["ss", "-lntp"], capture_output=True, text=True).stdout
out.write("proxy_listen_18080: %s\n" % ([l.strip() for l in ss.splitlines() if "18080" in l] or ["NO_LISTEN_18080"]))
out.close(); print(open(sys.argv[1], encoding="utf-8").read())
PY
CONN_OK=1
[ "$(grep -c 'TCP_CONNECT_OK' "$OUT/connectivity-post-recovery.txt")" = "4" ] || CONN_OK=0
grep -q 'TCP_CONNECT_FAIL' "$OUT/connectivity-post-recovery.txt" && CONN_OK=0
grep -q 'pid=1442' "$OUT/connectivity-post-recovery.txt" || CONN_OK=0
NB=$(grep '^nstat_before:' "$OUT/connectivity-post-recovery.txt" | awk '{print $(NF-1)}'); NA=$(grep '^nstat_after:' "$OUT/connectivity-post-recovery.txt" | awk '{print $(NF-1)}')
NSTAT_OK=1; [ "$NB" = "$NA" ] || NSTAT_OK=0
echo "connectivity_ok=$CONN_OK nstat_before=${NB:-?} nstat_after=${NA:-?} nstat_ok=$NSTAT_OK" | tee -a "$OUT/verify.txt"
python3 - "$OUT/isolation-recovery-event-D.json" "$OUT" "$SHA" "$RC" "$V" "$R" "$DIST_OK" "$CONN_OK" "$NB" "$NA" "$NSTAT_OK" <<'PY'
import json, sys, time
o, out, sha, rc, v, r, dist, conn, nb, na, nok = sys.argv[1:12]
json.dump({"schema": "g3-isolation-recovery-event-v1", "event": "isolation-recovery-event-D", "run_id": "g3-r3-20270101",
           "authority": "GPT建议136 §1 阶段 A (one-time isolation recovery; separate from consumed 六-A / event C)",
           "executed_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "script": "/root/g2/g1c_apply_isolation.sh", "script_sha256": sha,
           "apply_rc": int(rc), "ten_items_pass": v == "1", "ten_items_reasons": r or "none", "distro_states_ok": dist == "1",
           "connectivity_ok": conn == "1", "nstat_before": nb, "nstat_after": na, "nstat_ok": nok == "1",
           "consumed": True, "evidence_dir": out.replace("/mnt/d/", "D:/")}, open(o, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("json ->", o)
PY
if [ "$RC" = "0" ] && [ "$V" = "1" ] && [ "$CONN_OK" = "1" ] && [ "$NSTAT_OK" = "1" ]; then echo "RESULT=RECOVERED_EVENT_D"; else echo "RESULT=BLOCKED_ENV_FAILED_STOP_AND_REVIEW"; fi
echo "OUT=$OUT"
