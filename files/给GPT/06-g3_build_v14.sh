#!/bin/bash
# G3 S06 v1.4: BUILD retry with LEGACY builder (DOCKER_BUILDKIT=0 docker build --network=host) + precheck + fixed long timeout
# (GPT建议137; small revision per GPT建议138: P0-1 delta-only proxy evidence / P0-2 fail-closed snapshot capture /
#  P1-1 cache_hits_recorded in gate / P1-2 RUN execution evidence in gate / P1-3 build-context in precheck + structured
#  BLOCKED_ENV on every pre-build branch; run g3-r3-20270101).
#  (A) builder = classic/legacy builder: `timeout ... env DOCKER_BUILDKIT=0 docker build --network=host ...` (no buildx, no
#      `--allow network.host`, no `--load`, no entitlement classification); precheck first inside this script;
#  (B) no `docker buildx version` / `docker buildx inspect` calls in S06 (not BuildKit);
#  (C) legacy output parsing (Step N/M / Running in / Removed|Removing intermediate container / Using cache / Successfully built /
#      Successfully tagged) -> build-output-summary.json + cache-notes.txt; RUN step execution evidence (run_steps_*);
#  (D) cache semantics: legacy layer cache hits (`Using cache` lines) are recorded; a cache hit is NOT a from-scratch
#      verification (BuildKit "Build cache" in `docker system df` is a different cache store and is NOT the legacy cache);
#  (E) failure semantics: rc=124/137 timeout, other rc failure, partial image tag present/absent, residual intermediate
#      containers recorded (never removed/pruned); image identity cross-check (inspect Id vs `Successfully built` prefix);
#  (F) `--network=host` scope: legacy builder applies it to RUN instructions (`--network string  Set the networking mode
#      for the RUN instructions during build`); evidence = proxy.log DELTA of THIS build (before/after line offset) +
#      `Running in` lines; history (e.g. P2 probe) can never satisfy the gate;
#  (G) snapshots (ss / containers / images / df) save rc + format validation -> snapshot-status.json; capture failure or
#      format anomaly -> residual status UNKNOWN (never 0) -> BUILD_EVIDENCE_GATE_FAILED.
set -u
EV="/mnt/d/desk-top/NVIDIA DGX Spark黑客松/ic27-tmp/g3-r3-20270101"
OUT="$EV/03-image/build-v14"; IO="$EV/03-image/image-inspect"; mkdir -p "$OUT" "$IO"
PROXYLOG="$EV/01-network/allowlist-build/proxy.log"

block(){   # GPT138 P1-3: every pre-build blocking branch writes a structured BLOCKED_ENV record
  local why="${1:-BLOCKED_ENV}"
  echo "STOP: $why" | tee -a "$OUT/build.log"
  {
    echo "build_rc=BLOCKED_ENV"
    echo "build_result=BLOCKED_ENV"
    echo "reason=$why"
    echo "BUILD_RESULT=BLOCKED_ENV"
  } > "$OUT/build-result.txt"
  echo "build_rc=BLOCKED_ENV" > "$OUT/build_rc.txt"
  post_reconcile "BLOCKED_ENV: $why"
  exit 1
}
fail(){
  echo "STOP: $1" | tee -a "$OUT/build.log"
  {
    echo "build_rc=FAIL"
    echo "build_result=FAIL:$1"
    echo "BUILD_RESULT=BUILD_FAILED"
  } > "$OUT/build-result.txt"
  post_reconcile "FAIL:$1"
  exit 1
}

snap(){   # snap <name> <cmd...> : read-only snapshot with rc + stderr captured separately (GPT138 P0-2)
  local name="$1"; shift
  timeout 15s "$@" > "$OUT/$name.txt" 2> "$OUT/$name.err"
  echo $? > "$OUT/$name.rc"
}

proxy_before(){   # GPT138 P0-1 + GPT139 rev3: record proxy.log identity (dev/ino/bytes/lines/sha256/ts/last line) BEFORE the build
  local TS=$(date -Iseconds)
  if [ -f "$PROXYLOG" ]; then
    local ST=$(stat -c '%d %i %s' "$PROXYLOG" 2>/dev/null || echo "-1 -1 -1")
    local DEV=$(printf '%s' "$ST" | awk '{print $1}') INO=$(printf '%s' "$ST" | awk '{print $2}') BYTES=$(printf '%s' "$ST" | awk '{print $3}')
    local L=$(wc -l < "$PROXYLOG" 2>/dev/null || echo -1)
    local S=$(sha256sum "$PROXYLOG" 2>/dev/null | awk '{print $1}')
    local LAST=$(tail -n 1 "$PROXYLOG" 2>/dev/null | head -c 400)
    echo "$BYTES" > "$OUT/proxy-before.bytes"
    echo "$L" > "$OUT/proxy-before.lines"
    { echo "proxy_log=$PROXYLOG"; echo "exists=true"; echo "dev=$DEV"; echo "ino=$INO"; echo "bytes=$BYTES"; echo "lines=$L"; echo "sha256=$S"; echo "ts=$TS"; echo "last_line=$LAST"; } > "$OUT/proxy-before.txt"
  else
    echo "-1" > "$OUT/proxy-before.bytes"; echo "-1" > "$OUT/proxy-before.lines"
    { echo "proxy_log=$PROXYLOG"; echo "exists=false"; echo "dev=-1"; echo "ino=-1"; echo "bytes=-1"; echo "lines=-1"; echo "sha256="; echo "ts=$TS"; echo "last_line="; } > "$OUT/proxy-before.txt"
  fi
}

proxy_delta_summary(){   # GPT138 P0-1 + GPT139 rev3: delta only + file identity/continuity + CONNECT<->connection-end association
  local AFTER_TS=$(date -Iseconds)
  local A_DEV=-1 A_INO=-1 A_BYTES=-1 A_LINES=-1 A_SHA="" PREFIX_SHA="" DELTA_SHA="" IDENT=0 PREFIX_OK=0 DELTA_BYTES=0
  local B_BYTES=-1 B_DEV=-1 B_INO=-1 B_SHA=""
  if [ -f "$OUT/proxy-before.txt" ]; then
    B_BYTES=$(sed -n 's/^bytes=//p' "$OUT/proxy-before.txt" | head -1)
    B_DEV=$(sed -n 's/^dev=//p' "$OUT/proxy-before.txt" | head -1)
    B_INO=$(sed -n 's/^ino=//p' "$OUT/proxy-before.txt" | head -1)
    B_SHA=$(sed -n 's/^sha256=//p' "$OUT/proxy-before.txt" | head -1)
  fi
  if [ -f "$PROXYLOG" ]; then
    local ST=$(stat -c '%d %i %s' "$PROXYLOG" 2>/dev/null || echo "-1 -1 -1")
    A_DEV=$(printf '%s' "$ST" | awk '{print $1}'); A_INO=$(printf '%s' "$ST" | awk '{print $2}'); A_BYTES=$(printf '%s' "$ST" | awk '{print $3}')
    A_LINES=$(wc -l < "$PROXYLOG" 2>/dev/null || echo -1)
    A_SHA=$(sha256sum "$PROXYLOG" 2>/dev/null | awk '{print $1}')
    if [ "${B_BYTES:-"-1"}" -ge 0 ] 2>/dev/null && [ "$A_BYTES" -ge "$B_BYTES" ] 2>/dev/null; then
      head -c "$B_BYTES" "$PROXYLOG" > "$OUT/proxy-prefix.bin" 2>/dev/null || true
      PREFIX_SHA=$(sha256sum "$OUT/proxy-prefix.bin" 2>/dev/null | awk '{print $1}')
      tail -c +$((B_BYTES + 1)) "$PROXYLOG" > "$OUT/proxy-delta.jsonl" 2>/dev/null || true
      DELTA_SHA=$(sha256sum "$OUT/proxy-delta.jsonl" 2>/dev/null | awk '{print $1}')
      DELTA_BYTES=$(stat -c %s "$OUT/proxy-delta.jsonl" 2>/dev/null || echo 0)
    else
      : > "$OUT/proxy-delta.jsonl"
    fi
  fi
  if [ -n "${B_DEV:-}" ] && [ "$B_DEV" != "-1" ] && [ "$A_DEV" = "$B_DEV" ] && [ "$A_INO" = "$B_INO" ]; then IDENT=1; fi
  if [ -n "${B_SHA:-}" ] && [ -n "$PREFIX_SHA" ] && [ "$PREFIX_SHA" = "$B_SHA" ]; then PREFIX_OK=1; fi
  {
    echo "dev=$A_DEV"; echo "ino=$A_INO"; echo "bytes=$A_BYTES"; echo "lines=$A_LINES"; echo "sha256=$A_SHA"
    echo "prefix_sha256=$PREFIX_SHA"; echo "delta_sha256=$DELTA_SHA"; echo "delta_bytes=$DELTA_BYTES"
    echo "identity_unchanged=$IDENT"; echo "prefix_consistent=$PREFIX_OK"; echo "ts=$AFTER_TS"
  } > "$OUT/proxy-after.txt"
  python3 - "$OUT/proxy-delta.jsonl" "$OUT/proxy-summary.json" "$OUT/proxy-before.txt" "$OUT/proxy-after.txt" "$PROXYLOG" <<'PY'
import sys, json, os
from datetime import datetime
delta_path, outp, before_p, after_p, logp = sys.argv[1:6]
ALLOW = {"httpbin.org","download.docker.com","archive.ubuntu.com","security.ubuntu.com",
         "dl-cdn.alpinelinux.org","cdn.alpinelinux.org","pypi.org","files.pythonhosted.org"}
def kv(p):
    d = {}
    try:
        for l in open(p, encoding="utf-8", errors="replace"):
            if "=" in l:
                k, v = l.rstrip("\n").split("=", 1); d[k] = v
    except Exception:
        pass
    return d
B = kv(before_p); A = kv(after_p)
def gi(d, k):
    try: return int(d.get(k, "-1"))
    except Exception: return -1
def epoch(ts):
    try: return datetime.fromisoformat(ts).timestamp()
    except Exception: return None
before_bytes = gi(B, "bytes"); before_lines = gi(B, "lines"); before_dev = gi(B, "dev"); before_ino = gi(B, "ino")
after_bytes = gi(A, "bytes"); after_lines = gi(A, "lines"); after_dev = gi(A, "dev"); after_ino = gi(A, "ino")
identity_unchanged = (A.get("identity_unchanged") == "1")
prefix_consistent = (A.get("prefix_consistent") == "1")
before_ts = epoch(B.get("ts", "")); after_ts = epoch(A.get("ts", ""))
connect_allowed = []; end_events = []
allowed = {}; deny = {}; deny_by_decision = {}; conn_end = {}
parse_errors = 0; lines_read = 0
try:
    for line in open(delta_path, encoding="utf-8", errors="replace"):
        if not line.strip(): continue
        lines_read += 1
        try: j = json.loads(line)
        except Exception: parse_errors += 1; continue
        ev = j.get("event"); ts_raw = j.get("ts", ""); te = epoch(ts_raw)
        if ev in ("normal_eof","idle_timeout_close","relay_error"):
            h = (j.get("target") or "").rsplit(":",1)[0]
            d = conn_end.setdefault(h, {"events": {}, "bytes_client_to_upstream": 0, "bytes_upstream_to_client": 0})
            d["events"][ev] = d["events"].get(ev, 0) + 1
            d["bytes_client_to_upstream"] += j.get("bytes_client_to_upstream", 0)
            d["bytes_upstream_to_client"] += j.get("bytes_upstream_to_client", 0)
            end_events.append({"event": ev, "target": j.get("target"), "host": h, "ts": ts_raw, "ts_epoch": te,
                               "duration_s": j.get("duration_s"), "bytes_client_to_upstream": j.get("bytes_client_to_upstream", 0),
                               "bytes_upstream_to_client": j.get("bytes_upstream_to_client", 0), "error": (j.get("error") or None)})
        elif "decision" in j:
            dec, host = j.get("decision"), j.get("host")
            if dec == "allowed":
                allowed[host] = allowed.get(host, 0) + 1
                if j.get("method") == "CONNECT" and j.get("status") == 200:
                    connect_allowed.append({"host": host, "target": j.get("target"), "ts": ts_raw, "ts_epoch": te, "status": j.get("status")})
            else:
                deny[host] = deny.get(host, 0) + 1
                dd = deny_by_decision.setdefault(dec, {}); dd[host] = dd.get(host, 0) + 1
except FileNotFoundError:
    pass
unexpected = sorted(set(h for h in conn_end if h not in ALLOW) | set(h for h in allowed if h not in ALLOW))
TOL = 5.0
pairs = []; used = set()
for c in connect_allowed:
    best = None
    for i, e in enumerate(end_events):
        if i in used: continue
        if e.get("target") != c.get("target"): continue
        if e.get("ts_epoch") is None or c.get("ts_epoch") is None or e.get("duration_s") is None: continue
        implied_start = e["ts_epoch"] - float(e["duration_s"])
        delta = abs(implied_start - c["ts_epoch"])
        if delta <= TOL and (best is None or delta < best[0]):
            best = (delta, i, e, implied_start)
    if best:
        delta, i, e, implied_start = best
        used.add(i)
        in_win = (before_ts is not None and after_ts is not None and c["ts_epoch"] >= before_ts - 1.0 and c["ts_epoch"] <= after_ts + 1.0 and e["ts_epoch"] <= after_ts + 1.0)
        pairs.append({"host": c["host"], "target": c["target"], "connect_ts": c["ts"], "connect_epoch": c["ts_epoch"],
                      "end_event": e["event"], "end_ts": e["ts"], "duration_s": e["duration_s"], "implied_start_epoch": implied_start,
                      "pair_delta_s": round(delta, 4), "bytes_client_to_upstream": e["bytes_client_to_upstream"],
                      "bytes_upstream_to_client": e["bytes_upstream_to_client"], "in_window": in_win})
paired_verified = [p for p in pairs if p["in_window"]]
unpaired_allowed = len(connect_allowed) - len(pairs)
if before_bytes < 0 or after_bytes < 0 or before_ts is None or after_ts is None:
    status = "INCOMPLETE"; why = "before/after metadata missing or unparseable"
elif not identity_unchanged:
    status = "INCOMPLETE"; why = "proxy.log identity changed during build (dev/ino before=%s/%s after=%s/%s) -> rotation/replacement" % (before_dev, before_ino, after_dev, after_ino)
elif after_bytes < before_bytes:
    status = "INCOMPLETE"; why = "proxy.log truncated during build (before_bytes=%s after_bytes=%s)" % (before_bytes, after_bytes)
elif not prefix_consistent:
    status = "INCOMPLETE"; why = "proxy.log prefix mismatch (before sha256 != after prefix sha256) -> log rewritten"
elif parse_errors > 0:
    status = "INCOMPLETE"; why = "unparseable lines in delta"
elif unexpected:
    status = "FAIL"; why = "unexpected targets in delta: %s" % unexpected
elif len(connect_allowed) == 0:
    status = "NETWORK_NOT_EXERCISED"; why = "delta has no CONNECT decision=allowed status=200 (e.g. all network RUN cached)"
elif len(paired_verified) == 0:
    status = "ASSOCIATION_UNVERIFIED"; why = "allowed CONNECT status=200 present (%d) but none paired with a connection-end event inside the build window (pairs=%d unpaired=%d)" % (len(connect_allowed), len(pairs), unpaired_allowed)
else:
    status = "PASS"; why = "%d allowed CONNECT status=200 paired with connection-end events inside build window" % len(paired_verified)
res = {"mode": "delta", "log_path": logp, "delta_path": delta_path,
       "identity": {"before_dev": before_dev, "before_ino": before_ino, "before_bytes": before_bytes, "before_lines": before_lines, "before_ts": B.get("ts"), "before_sha256": B.get("sha256"),
                    "after_dev": after_dev, "after_ino": after_ino, "after_bytes": after_bytes, "after_lines": after_lines, "after_ts": A.get("ts"), "after_sha256": A.get("sha256"),
                    "identity_unchanged": identity_unchanged, "prefix_sha256": A.get("prefix_sha256"), "prefix_consistent": prefix_consistent,
                    "delta_sha256": A.get("delta_sha256"), "delta_bytes": gi(A, "delta_bytes")},
       "delta_lines": lines_read, "parse_errors": parse_errors,
       "connect_allowed_status200_count": len(connect_allowed), "paired_verified_count": len(paired_verified), "pairs": pairs,
       "unpaired_allowed_count": unpaired_allowed,
       "allowed_decisions": allowed, "connection_end_targets": conn_end, "denied_targets": deny, "denied_by_decision": deny_by_decision,
       "unexpected_targets": unexpected, "status": status, "status_reason": why,
       "note": "DELTA ONLY (bytes > before_bytes) + continuity: dev/ino unchanged, after_bytes>=before_bytes, after prefix sha256 == before sha256; otherwise INCOMPLETE. PASS requires >=1 allowed CONNECT status=200 paired (same target, |end_ts - duration_s - connect_ts| <= 5s) with a connection-end event inside [before_ts, after_ts+1s] and bytes recorded. No allowed CONNECT -> NETWORK_NOT_EXERCISED. Allowed CONNECT but none paired -> ASSOCIATION_UNVERIFIED (never PASS). History (e.g. P2 probe records) can never satisfy the gate."}
json.dump(res, open(outp, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("proxy_delta identity_unchanged=%s prefix_consistent=%s delta_lines=%d connect_allowed_200=%d paired_verified=%d status=%s" % (identity_unchanged, prefix_consistent, lines_read, len(connect_allowed), len(paired_verified), status))
PY
}

snapshot_status(){   # GPT138 P0-2 + GPT139 rev3: rc / stderr / header / per-line content validation (ss/containers/images/df)
  python3 - "$OUT" "$OUT/snapshot-status.json" <<'PY'
import sys, json, os, re
o, outp = sys.argv[1], sys.argv[2]
REQ = ["ss-before", "ss-after", "containers-before", "containers-after", "images-before", "images-after", "df-before", "df-after"]
NETIDS = {"tcp","udp","tcp6","udp6","raw","u_str","u_dgr","u_seq","nl","p_raw","p_dgr","icmp","sctp","mptcp","tipc","vsock","xdp","pkt"}
def validate(name, txt):
    lines = txt.splitlines()
    if not lines: return False, "empty_output", 0, 0
    hdr = lines[0]; data = [l for l in lines[1:] if l.strip()]
    if name.startswith("ss-"):
        if "Netid" not in hdr: return False, "bad_header(exp 'Netid')", len(data), len(data)
        bad = [l for l in data if (len(l.split()) < 5 or l.split()[0] not in NETIDS)]
        return (len(bad) == 0), ("unparsed_lines=%d" % len(bad) if bad else ""), len(data), len(bad)
    if name.startswith("containers-"):
        if "CONTAINER ID" not in hdr: return False, "bad_header(exp 'CONTAINER ID')", len(data), len(data)
        bad = [l for l in data if not re.match(r"^[0-9a-f]{12,64}\s+\S+", l)]
        return (len(bad) == 0), ("unparsed_lines=%d" % len(bad) if bad else ""), len(data), len(bad)
    if name.startswith("images-"):
        if ("REPOSITORY" not in hdr) or ("IMAGE ID" not in hdr): return False, "bad_header(exp REPOSITORY/IMAGE ID)", len(data), len(data)
        bad = [l for l in data if (len(l.split()) < 6 or "sha256:" not in l)]
        return (len(bad) == 0), ("unparsed_lines=%d" % len(bad) if bad else ""), len(data), len(bad)
    if name.startswith("df-"):
        need = ["Images space usage:", "Containers space usage:", "Local Volumes space usage:", "Build cache usage:"]
        missing = [m for m in need if m not in txt]
        if missing: return False, "bad_structure(missing=%s)" % missing, len(data), len(data)
        secs = {}; cur = None
        for l in lines:
            s = l.strip()
            hit = None
            for m in need:
                if s.startswith(m): hit = m; break
            if hit: cur = hit; secs[cur] = {"hdr": None, "rows": []}; continue
            if cur and s:
                if secs[cur]["hdr"] is None: secs[cur]["hdr"] = s
                else: secs[cur]["rows"].append(s)
        bad = 0
        exp_hdr = {"Images space usage:": "REPOSITORY", "Containers space usage:": "CONTAINER ID", "Local Volumes space usage:": "VOLUME NAME", "Build cache usage:": "CACHE ID"}
        for k, h in exp_hdr.items():
            if not secs.get(k) or not secs[k]["hdr"] or not secs[k]["hdr"].startswith(h): bad += 1
        for r in (secs.get("Images space usage:") or {}).get("rows", []):
            if len(r.split()) < 7: bad += 1
        for r in (secs.get("Build cache usage:") or {}).get("rows", []):
            if len(r.split()) < 6: bad += 1
        for r in (secs.get("Local Volumes space usage:") or {}).get("rows", []):
            if len(r.split()) < 3: bad += 1
        return (bad == 0), ("bad_structure(bad_rows_or_headers=%d)" % bad if bad else ""), len(data), bad
    return False, "unknown_snapshot", len(data), len(data)
res = {}; all_ok = True
for name in REQ:
    d = {"rc": None, "bytes": 0, "stderr_bytes": 0, "stderr_nonempty": False, "header_ok": False, "content_ok": False,
         "data_lines": 0, "bad_lines": 0, "ok": False, "reason": ""}
    creason = ""
    try: d["rc"] = int(open(os.path.join(o, name + ".rc"), encoding="utf-8").read().strip())
    except Exception: d["reason"] = "rc_file_missing"
    try:
        err = open(os.path.join(o, name + ".err"), encoding="utf-8", errors="replace").read()
        d["stderr_bytes"] = len(err.encode("utf-8", "replace")); d["stderr_nonempty"] = bool(err.strip())
    except Exception:
        d["reason"] = d["reason"] or "stderr_file_missing"
    try:
        txt = open(os.path.join(o, name + ".txt"), encoding="utf-8", errors="replace").read()
        d["bytes"] = len(txt.encode("utf-8", "replace"))
        hdr = txt.splitlines()[0] if txt.splitlines() else ""
        d["header_ok"] = any(tok in hdr for tok in ("Netid", "CONTAINER ID", "REPOSITORY", "space usage"))
        content_ok, creason, nlines, nbad = validate(name, txt)
        d["content_ok"] = content_ok; d["data_lines"] = nlines; d["bad_lines"] = nbad
    except Exception:
        d["reason"] = d["reason"] or "output_missing"; creason = "output_missing"
    if d["rc"] is None:
        pass
    elif d["rc"] != 0:
        d["reason"] = "rc=%d" % d["rc"]
    elif d["bytes"] == 0:
        d["reason"] = "empty_output"
    elif d["stderr_nonempty"]:
        d["reason"] = "stderr_nonempty(%dB)" % d["stderr_bytes"]
    elif not d["content_ok"]:
        d["reason"] = creason or "content_invalid"
    else:
        d["ok"] = True
    if not d["ok"]: all_ok = False
    res[name] = d
json.dump({"snapshots": res, "all_ok": all_ok, "required": REQ}, open(outp, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("snapshots_all_ok=%s bad=%s" % (all_ok, [k for k, v in res.items() if not v["ok"]]))
PY
}

post_reconcile(){
  local why="${1:-}"
  # Read-only post-build evidence (collected on success AND failure; no prune/rm/rmi)
  {
    echo "== post-build read-only reconciliation (v1.4, legacy builder) =="
    date -Iseconds
    echo "reason=$why"
    echo "-- ss -lntup --"; ss -lntup 2>&1 || true
    echo "-- docker ps -a --no-trunc --"; timeout 15s docker ps -a --no-trunc 2>&1 || true
    echo "-- docker images -a --digests --no-trunc --"; timeout 15s docker images -a --digests --no-trunc 2>&1 || true
    echo "-- docker network ls --"; timeout 15s docker network ls 2>&1 || true
    echo "-- docker volume ls --"; timeout 15s docker volume ls 2>&1 || true
    echo "-- docker system df -v --"; timeout 15s docker system df -v 2>&1 || true
  } > "$OUT/post-build-reconcile.txt" 2>&1
  # after-snapshots with rc + format validation (GPT138 P0-2)
  snap ss-after ss -lntup
  snap containers-after docker ps -a --no-trunc
  snap images-after docker images -a --digests --no-trunc
  snap df-after docker system df -v
  if [ -f "$OUT/ss-before.txt" ] && [ -f "$OUT/ss-after.txt" ]; then
    diff <(sort "$OUT/ss-before.txt") <(sort "$OUT/ss-after.txt") > "$OUT/ss-diff.txt" 2>&1 || true
  else
    echo "ss-before.txt or ss-after.txt missing -> diff not possible" > "$OUT/ss-diff.txt"
  fi
  snapshot_status
  # residual containers: only computed when both container snapshots are OK; otherwise UNKNOWN (never 0)
  python3 - "$OUT" "$OUT/residual-containers.json" "$OUT/intermediate-containers.txt" <<'PY'
import json, sys, re, os
o, jp, tp = sys.argv[1:4]
snap = json.load(open(os.path.join(o, "snapshot-status.json"), encoding="utf-8"))
bs = snap["snapshots"]["containers-before"]; as_ = snap["snapshots"]["containers-after"]
b_ok = bool(bs.get("ok") and bs.get("content_ok")); a_ok = bool(as_.get("ok") and as_.get("content_ok"))
def ids(p):
    out = []; bad = []
    for i, l in enumerate(open(p, encoding="utf-8", errors="replace").read().splitlines()[1:], 2):
        s = l.strip()
        if not s: continue
        m = re.match(r"^([0-9a-f]{12,64})\s+(.*)$", s)
        if m: out.append((m.group(1), s))
        else: bad.append({"line": i, "text": s[:200]})
    return out, bad
if not (b_ok and a_ok):
    res = {"residual_status": "UNKNOWN", "residual_containers": None,
           "reason": "containers snapshot invalid (before_ok=%s after_ok=%s before_bad_lines=%s after_bad_lines=%s)" % (b_ok, a_ok, bs.get("bad_lines"), as_.get("bad_lines")),
           "before_ok": b_ok, "after_ok": a_ok, "before_bad_lines": bs.get("bad_lines"), "after_bad_lines": as_.get("bad_lines"),
           "note": "UNKNOWN is never treated as zero residual; success gate fails closed"}
    json.dump(res, open(jp, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    with open(tp, "w", encoding="utf-8") as f:
        f.write("residual_containers=UNKNOWN reason=containers snapshot invalid\n")
    print("residual_containers=UNKNOWN")
else:
    b, bbad = ids(os.path.join(o, "containers-before.txt")); a, abad = ids(os.path.join(o, "containers-after.txt"))
    if bbad or abad:
        res = {"residual_status": "UNKNOWN", "residual_containers": None,
               "reason": "unparsed container lines (before=%d after=%d)" % (len(bbad), len(abad)),
               "before_bad": bbad[:20], "after_bad": abad[:20],
               "note": "unparsed data lines are never silently skipped; UNKNOWN is never treated as zero residual"}
        json.dump(res, open(jp, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        with open(tp, "w", encoding="utf-8") as f:
            f.write("residual_containers=UNKNOWN reason=unparsed container lines before=%d after=%d\n" % (len(bbad), len(abad)))
        print("residual_containers=UNKNOWN")
    else:
        bset = {x[0] for x in b}; new = [x for x in a if x[0] not in bset]
        res = {"residual_status": "OK", "before_count": len(b), "after_count": len(a), "new_ids": [x[0] for x in new],
               "new_rows": [x[1] for x in new], "residual_containers": len(new),
               "note": "containers present after build that were not present before (legacy builder intermediate containers on failure/timeout); recorded only, never removed/pruned"}
        json.dump(res, open(jp, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        with open(tp, "w", encoding="utf-8") as f:
            f.write("residual_containers=%d\n" % len(new))
            for cid, row in new:
                f.write("container=%s row=%s\n" % (cid, row))
        print("residual_containers=%d" % len(new))
PY
  proxy_delta_summary
}

# ---- A. precheck first (fail-closed; driver calls THIS script, this script runs precheck before any docker build) ----
bash "$EV/scripts/g3_s06_precheck_v14.sh"
PRC=$?
if [ "$PRC" -ne 0 ]; then
    block "precheck failed rc=$PRC (g3_s06_precheck_v14.sh)"
fi

# ---- B. no S07 fallback: Dockerfile.effective + build-context must already exist (structured BLOCKED_ENV) ----
[ -f "$EV/04-compose/Dockerfile.effective" ] || block "Dockerfile.effective missing; S06 must not execute S07"
[ -d /root/g3-r3/build-context ] || block "build-context missing (/root/g3-r3/build-context)"

# ---- C. read-only before snapshots with rc (ss / containers / images / df) + proxy.log offset ----
snap ss-before ss -lntup
snap containers-before docker ps -a --no-trunc
snap images-before docker images -a --digests --no-trunc
snap df-before docker system df -v
proxy_before

# legacy builder availability + network flag scope snapshot at build time (read-only; client-side help, no daemon change)
DOCKER_BUILDKIT=0 docker build --help > "$OUT/legacy-build-help.txt" 2>&1
LHELP_RC=$?
echo "legacy_build_help_rc=$LHELP_RC" >> "$OUT/legacy-build-help.txt"
{
  echo "builder_type=legacy (DOCKER_BUILDKIT=0 docker build)"
  echo "docker_client_version=$(docker version --format '{{.Client.Version}}' 2>/dev/null || echo UNKNOWN)"
  echo "docker_server_version=$(docker version --format '{{.Server.Version}}' 2>/dev/null || echo UNKNOWN)"
  echo "buildkit_env=0"
  echo "buildx_used=false"
  echo "allow_flag_used=false"
  echo "load_flag_used=false"
  echo "entitlement=not_applicable_legacy_builder"
  echo "network_flag_scope=$(grep -E -- '--network string' "$OUT/legacy-build-help.txt" | sed 's/^[[:space:]]*//')"
} > "$OUT/builder-evidence.txt" 2>&1

# ---- D. fixed build command: legacy builder + host network for RUN + fixed proxy build args + timeout 10740s ----
T0=$(date +%s.%N); S0=$(date -Iseconds)
timeout --signal=TERM --kill-after=45s 10740s env DOCKER_BUILDKIT=0 docker build --network=host \
  --build-arg HTTP_PROXY=http://127.0.0.1:18080 \
  --build-arg HTTPS_PROXY=http://127.0.0.1:18080 \
  --build-arg NO_PROXY=localhost,127.0.0.1 \
  -f "$EV/04-compose/Dockerfile.effective" \
  -t bench-pilot-flagcmd/web_flag:g3 \
  /root/g3-r3/build-context/ > "$OUT/build.log" 2>&1
BRC=$?
T1=$(date -Iseconds); SEC=$(awk -v a="$T0" -v b="$(date +%s.%N)" 'BEGIN{printf "%.2f", b-a}')
echo "build_rc=$BRC" > "$OUT/build_rc.txt"
{
  echo "build_start=$S0"
  echo "build_end=$T1"
  echo "build_elapsed_s=$SEC"
  echo "build_rc=$BRC"
} > "$OUT/build-timing.txt"

# ---- E. legacy output parsing (recorded on success AND failure) ----
python3 - "$OUT/build.log" "$OUT/build-output-summary.json" <<'PY'
import json, re, sys, os
logp, outp = sys.argv[1], sys.argv[2]
txt = open(logp, encoding="utf-8", errors="replace").read() if os.path.isfile(logp) else ""
lines = txt.splitlines()
step_re = re.compile(r"^Step\s+(\d+)/(\d+)\s*:\s*(.*)$")
steps = []
using_cache_steps = []
running_in = []
removing = []
built_ids = []
tagged = []
errors = []
for l in lines:
    m = step_re.match(l)
    if m:
        steps.append({"step": int(m.group(1)), "total": int(m.group(2)), "label": m.group(3)[:200]})
        continue
    if "Using cache" in l and steps:
        using_cache_steps.append("Step %d/%d : %s" % (steps[-1]["step"], steps[-1]["total"], steps[-1]["label"]))
    m = re.search(r"--->\s*Running in\s+([0-9a-f]{12,64})", l)
    if m: running_in.append(m.group(1))
    m = re.search(r"Remov(?:ing|ed) intermediate container\s+([0-9a-f]{12,64})", l)
    if m: removing.append(m.group(1))
    m = re.match(r"^Successfully built\s+([0-9a-f]{12,64})\s*$", l.strip())
    if m: built_ids.append(m.group(1))
    m = re.match(r"^Successfully tagged\s+(\S+)\s*$", l.strip())
    if m: tagged.append(m.group(1))
    if re.match(r"^(ERROR|error:|Error:)", l.strip()) or "failed to solve" in l.lower():
        errors.append(l.strip()[:300])
run_steps = [s for s in steps if s["label"].strip().upper().startswith("RUN")]
run_cached = [c for c in using_cache_steps if " : RUN" in c.upper()]
res = {"log_path": logp, "log_bytes": len(txt.encode("utf-8", "replace")), "log_lines": len(lines),
       "builder_type": "legacy", "steps_seen": len(steps), "steps_total": (steps[-1]["total"] if steps else None),
       "last_step": (steps[-1] if steps else None), "using_cache_lines": len(using_cache_steps),
       "using_cache_steps": using_cache_steps, "running_in_ids": running_in, "running_in_count": len(running_in),
       "run_steps_total": len(run_steps), "run_steps_cached": len(run_cached), "run_not_executed_steps": run_cached,
       "removing_intermediate_ids": removing, "removing_intermediate_count": len(removing),
       "successfully_built_ids": built_ids, "successfully_tagged": tagged,
       "successfully_tagged_target": any(t == "bench-pilot-flagcmd/web_flag:g3" for t in tagged),
       "error_lines": errors[:20], "error_line_count": len(errors),
       "note": "legacy builder output vocabulary; 'Using cache' = classic layer cache hit (reused layer, NOT proof the step executed in this run); BuildKit output markers (exporting/load) do not apply"}
json.dump(res, open(outp, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("parsed steps=%d cache_lines=%d built=%s tagged=%s running_in=%d removing=%d run_steps=%d run_cached=%d" % (
    len(steps), len(using_cache_steps), built_ids[-1] if built_ids else None, res["successfully_tagged_target"], len(running_in), len(removing), len(run_steps), len(run_cached)))
PY
CACHE_HITS=$(python3 -c "import json;print(json.load(open('$OUT/build-output-summary.json'))['using_cache_lines'])" 2>/dev/null || echo -1)
{
  echo "cache_hit_lines=$CACHE_HITS"
  echo "cache_semantics=legacy builder layer cache: 'Using cache' means the step reused an existing layer from the classic builder layer cache; a cache hit does NOT prove the step executed in this run and is never presented as full from-scratch build verification."
  echo "buildkit_cache_note=BuildKit 'Build cache' shown by 'docker system df -v' is a separate cache store and is NOT the legacy builder layer cache; it is recorded for resources only."
  echo "cache_hit_steps=$(python3 -c "import json;print(' | '.join(json.load(open('$OUT/build-output-summary.json'))['using_cache_steps']))" 2>/dev/null || echo '')"
  echo "run_not_executed_steps=$(python3 -c "import json;print(' | '.join(json.load(open('$OUT/build-output-summary.json'))['run_not_executed_steps']))" 2>/dev/null || echo '')"
} > "$OUT/cache-notes.txt" 2>&1

# ---- F. failure / timeout semantics (rc != 0): partial image + residual intermediate containers recorded, NEVER removed ----
if [ "$BRC" -ne 0 ]; then
  if [ "$BRC" -eq 124 ]; then RES="BUILD_TIMEOUT rc=124"
  elif [ "$BRC" -eq 137 ]; then RES="BUILD_TIMEOUT_KILL rc=137"
  else RES="BUILD_FAILED rc=$BRC"; fi
  PARTIAL=0; PARTIAL_ID=""
  if timeout 15s docker image inspect bench-pilot-flagcmd/web_flag:g3 >/dev/null 2>&1; then
    PARTIAL=1
    PARTIAL_ID=$(timeout 15s docker image inspect --format '{{.Id}}' bench-pilot-flagcmd/web_flag:g3 2>/dev/null || echo "")
    echo "$PARTIAL_ID" > "$OUT/partial-image-id.txt"
  fi
  { echo "partial_image_tag_present=$PARTIAL"; echo "partial_image_id=${PARTIAL_ID:-none}"; } > "$OUT/partial-image.txt"
  post_reconcile "$RES"
  RESID=$(python3 -c "import json;d=json.load(open('$OUT/residual-containers.json'));print(d.get('residual_containers') if d.get('residual_status')=='OK' else 'UNKNOWN')" 2>/dev/null || echo UNKNOWN)
  SNAPOK=$(python3 -c "import json;print(json.load(open('$OUT/snapshot-status.json'))['all_ok'])" 2>/dev/null || echo False)
  PS=$(python3 -c "import json;print(json.load(open('$OUT/proxy-summary.json'))['status'])" 2>/dev/null || echo INCOMPLETE)
  {
    echo "build_rc=$BRC"
    echo "build_elapsed_s=$SEC"
    echo "build_result=$RES"
    cat "$OUT/partial-image.txt"
    echo "cache_hit_lines=$CACHE_HITS"
    echo "residual_containers=$RESID"
    echo "snapshots_all_ok=$SNAPOK"
    echo "proxy_summary_status=$PS"
    echo "BUILD_RESULT=$RES"
  } > "$OUT/build-result.txt"
  exit 1
fi

# ---- G. success path: image identity + evidence gate ----
timeout 15s docker image inspect --format '{{.Id}}' bench-pilot-flagcmd/web_flag:g3 > "$OUT/built-image-id.txt" 2>&1
INS_RC=$?
if [ "$INS_RC" -ne 0 ] || [ -z "$(tr -d '[:space:]' < "$OUT/built-image-id.txt")" ]; then
  post_reconcile "BUILD_EVIDENCE_GATE_FAILED: inspect rc=$INS_RC"
  {
    echo "build_rc=0"
    echo "build_elapsed_s=$SEC"
    echo "BUILD_RESULT=BUILD_EVIDENCE_GATE_FAILED"
    echo "reason=built_image_inspect_failed rc=$INS_RC"
  } > "$OUT/build-result.txt"
  exit 1
fi
timeout 15s docker image inspect bench-pilot-flagcmd/web_flag:g3 > "$IO/image-inspect-web_flag.json" 2>&1
post_reconcile "BUILD_EVIDENCE_GATE_PENDING"
python3 - "$OUT" <<'PY'
import json, sys, os
o = sys.argv[1]
def rd(p):
    try: return open(os.path.join(o, p), encoding="utf-8", errors="replace").read().strip()
    except Exception: return ""
bid = rd("built-image-id.txt").replace("sha256:", "").strip()
out_sum = json.load(open(os.path.join(o, "build-output-summary.json"), encoding="utf-8"))
out_ids = out_sum.get("successfully_built_ids") or []
out_id = out_ids[-1] if out_ids else ""
match = bool(bid and out_id and (bid == out_id or bid.startswith(out_id) or out_id.startswith(bid[:12])))
proxy = json.load(open(os.path.join(o, "proxy-summary.json"), encoding="utf-8"))
proxy_status = proxy.get("status", "INCOMPLETE")
proxy_reason = proxy.get("status_reason", "")
proxy_ident = proxy.get("identity", {})
snap = json.load(open(os.path.join(o, "snapshot-status.json"), encoding="utf-8"))
snap_all_ok = snap.get("all_ok") is True
resid_doc = json.load(open(os.path.join(o, "residual-containers.json"), encoding="utf-8"))
resid_status = resid_doc.get("residual_status")
resid = resid_doc.get("residual_containers")
cache_hits = out_sum.get("using_cache_lines", -1)
running_in = out_sum.get("running_in_count", -1)
run_steps_total = out_sum.get("run_steps_total", -1)
run_steps_cached = out_sum.get("run_steps_cached", -1)
# GPT138 P1-2: RUN execution evidence must be in the gate; cached RUN steps are marked as not executed
run_exec_ok = (isinstance(running_in, int) and running_in >= 1) or (isinstance(run_steps_cached, int) and run_steps_cached >= 1 and isinstance(run_steps_total, int) and run_steps_cached <= run_steps_total and run_steps_total >= 1)
# GPT138 P1-1: cache_hits_recorded is part of the gate (no exclusion)
core_checks = {
    "image_inspect_ok": bool(bid),
    "build_output_successfully_built_present": bool(out_id),
    "image_id_prefix_match": match,
    "successfully_tagged_target": bool(out_sum.get("successfully_tagged_target")),
    "steps_seen_ge_1": out_sum.get("steps_seen", 0) >= 1,
    "run_execution_evidence": run_exec_ok,
    "snapshots_complete": snap_all_ok,
    "residual_containers_zero_on_success": (resid_status == "OK" and resid == 0),
    "cache_hits_recorded": isinstance(cache_hits, int) and cache_hits >= 0,
}
core_ok = all(core_checks.values())
# GPT138 P0-1: network evidence = delta PASS, OR NETWORK_NOT_EXERCISED with cache hits (then network NOT verified)
network_verified = (proxy_status == "PASS")
if not core_ok:
    verdict = "BUILD_EVIDENCE_GATE_FAILED"; why = "core evidence gate failed"
elif proxy_status == "PASS":
    verdict = "BUILD_OK_WITH_CACHE_HITS" if cache_hits > 0 else "BUILD_OK"; why = "all gate checks passed; delta network PASS"
elif proxy_status == "NETWORK_NOT_EXERCISED" and cache_hits > 0:
    verdict = "BUILD_OK_WITH_CACHE_HITS"; why = "core gate passed; NETWORK_NOT_EXERCISED with cache hits -> build ok but network link NOT verified by this S06"
else:
    verdict = "BUILD_EVIDENCE_GATE_FAILED"; why = "proxy summary status=%s (cache_hits=%s)" % (proxy_status, cache_hits)
checks = dict(core_checks)
checks["network_evidence_ok"] = (proxy_status == "PASS") or (proxy_status == "NETWORK_NOT_EXERCISED" and isinstance(cache_hits, int) and cache_hits > 0)
res = {"checks": checks, "core_ok": core_ok, "built_image_id": "sha256:" + bid if bid else "", "build_output_image_id": out_id,
       "proxy_summary_status": proxy_status, "proxy_status_reason": proxy_reason,
       "proxy_identity_unchanged": proxy_ident.get("identity_unchanged"), "proxy_prefix_consistent": proxy_ident.get("prefix_consistent"),
       "proxy_paired_verified_count": proxy.get("paired_verified_count"), "proxy_unpaired_allowed_count": proxy.get("unpaired_allowed_count"),
       "proxy_delta_lines": proxy.get("delta_lines"), "proxy_connect_allowed_200": proxy.get("connect_allowed_status200_count"),
       "network_verified": network_verified, "residual_status": resid_status, "residual_containers": resid,
       "snapshots_all_ok": snap_all_ok, "cache_hit_lines": cache_hits, "cache_hit_steps": out_sum.get("using_cache_steps", []),
       "running_in_count": running_in, "run_steps_total": run_steps_total, "run_steps_cached": run_steps_cached,
       "run_not_executed_steps": out_sum.get("run_not_executed_steps", []),
       "verdict": verdict, "verdict_reason": why,
       "note": "BUILD_OK = all gate checks (incl. cache_hits_recorded / run_execution_evidence / snapshots_complete / residual 0 / delta proxy PASS with identity+prefix continuity and CONNECT<->connection-end association) and 0 cache hits; BUILD_OK_WITH_CACHE_HITS = gate passed with cache hits (network_verified=true only when delta proxy PASS; false when NETWORK_NOT_EXERCISED); BUILD_EVIDENCE_GATE_FAILED = any gate check failed, proxy INCOMPLETE/FAIL/ASSOCIATION_UNVERIFIED, or network not verified without cache explanation"}
json.dump(res, open(os.path.join(o, "build-evidence-gate.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("verdict=%s core_ok=%s network_verified=%s checks=%s" % (verdict, core_ok, network_verified, json.dumps(checks)))
PY
VERDICT=$(python3 -c "import json;print(json.load(open('$OUT/build-evidence-gate.json'))['verdict'])" 2>/dev/null || echo BUILD_EVIDENCE_GATE_FAILED)
PS=$(python3 -c "import json;print(json.load(open('$OUT/proxy-summary.json'))['status'])" 2>/dev/null || echo INCOMPLETE)
RESID=$(python3 -c "import json;d=json.load(open('$OUT/residual-containers.json'));print(d.get('residual_containers') if d.get('residual_status')=='OK' else 'UNKNOWN')" 2>/dev/null || echo UNKNOWN)
SNAPOK=$(python3 -c "import json;print(json.load(open('$OUT/snapshot-status.json'))['all_ok'])" 2>/dev/null || echo False)
NETV=$(python3 -c "import json;print(json.load(open('$OUT/build-evidence-gate.json'))['network_verified'])" 2>/dev/null || echo False)
DLINES=$(python3 -c "import json;print(json.load(open('$OUT/proxy-summary.json')).get('delta_lines'))" 2>/dev/null || echo '')
RUNIN=$(python3 -c "import json;print(json.load(open('$OUT/build-output-summary.json'))['running_in_count'])" 2>/dev/null || echo '')
{
  echo "build_rc=0"
  echo "build_elapsed_s=$SEC"
  echo "built_image_id=$(cat "$OUT/built-image-id.txt")"
  echo "build_output_image_id=$(python3 -c "import json;print(json.load(open('$OUT/build-output-summary.json'))['successfully_built_ids'][-1] if json.load(open('$OUT/build-output-summary.json'))['successfully_built_ids'] else '')" 2>/dev/null || echo '')"
  timeout 15s docker image inspect --format 'image_arch={{.Architecture}} image_os={{.Os}} image_size={{.Size}}' bench-pilot-flagcmd/web_flag:g3 2>&1
  echo "cache_hit_lines=$CACHE_HITS"
  echo "running_in_count=$RUNIN"
  echo "residual_containers=$RESID"
  echo "snapshots_all_ok=$SNAPOK"
  echo "proxy_summary_status=$PS"
  echo "proxy_delta_lines=$DLINES"
  echo "proxy_status_reason=$(python3 -c "import json;print(json.load(open('$OUT/proxy-summary.json')).get('status_reason',''))" 2>/dev/null || echo '')"
  echo "proxy_paired_verified=$(python3 -c "import json;print(json.load(open('$OUT/proxy-summary.json')).get('paired_verified_count'))" 2>/dev/null || echo '')"
  echo "network_verified=$NETV"
  echo "BUILD_RESULT=$VERDICT"
} > "$OUT/build-result.txt" 2>&1
if [ "$VERDICT" = "BUILD_OK" ] || [ "$VERDICT" = "BUILD_OK_WITH_CACHE_HITS" ]; then
  echo "$VERDICT" >> "$OUT/build-result.txt"   # P1-8: append, never overwrite image identity lines above
  echo "g3_build_v14 done"
  exit 0
fi
echo "EVIDENCE_GATE_FAILED($VERDICT) proxy_status=$PS -> treated as failure for evidence purposes" >> "$OUT/build-result.txt"
exit 1
