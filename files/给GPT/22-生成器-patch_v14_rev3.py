# -*- coding: utf-8 -*-
"""patch_v14_rev3.py — GPT建议139 rev3 small revision of g3_build_v14.sh:
P0-1: proxy.log file identity + continuity (dev/ino/bytes/sha256/prefix) + CONNECT<->connection-end association
P0-2: snapshot per-line content validation + stderr handling; container residual UNKNOWN on any unparsed line."""
import hashlib, pathlib, sys
sys.stdout.reconfigure(encoding="utf-8")
SC = pathlib.Path(r"D:/desk-top/NVIDIA DGX Spark黑客松/ic27-tmp/g3-r3-20270101/scripts")
p = SC / "g3_build_v14.sh"
t = p.read_text(encoding="utf-8")

NEW_PROXY = r'''proxy_delta_summary(){   # GPT138 P0-1 + GPT139 rev3: delta only + file identity/continuity + CONNECT<->connection-end association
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

'''

NEW_SNAP = r'''snapshot_status(){   # GPT138 P0-2 + GPT139 rev3: rc / stderr / header / per-line content validation (ss/containers/images/df)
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
        if "TYPE" not in hdr or missing: return False, "bad_structure(missing=%s)" % missing, len(data), len(data)
        secs = {}; cur = None
        for l in lines:
            s = l.strip()
            if s in need: cur = s; secs[cur] = {"hdr": None, "rows": []}; continue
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
        d["header_ok"] = any(tok in hdr for tok in ("Netid", "CONTAINER ID", "REPOSITORY", "TYPE"))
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

'''

NEW_RESID = r'''  python3 - "$OUT" "$OUT/residual-containers.json" "$OUT/intermediate-containers.txt" <<'PY'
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
'''

# A) replace proxy_delta_summary
a0 = t.index("proxy_delta_summary(){")
a1 = t.index("snapshot_status(){")
t = t[:a0] + NEW_PROXY + t[a1:]
# B) replace snapshot_status
b0 = t.index("snapshot_status(){")
b1 = t.index("post_reconcile(){")
t = t[:b0] + NEW_SNAP + t[b1:]
# C) replace residual python block (from the python3 line to the closing PY before proxy_delta_summary call inside post_reconcile)
c_marker = '  python3 - "$OUT" "$OUT/residual-containers.json" "$OUT/intermediate-containers.txt" <<\'PY\''
c0 = t.index(c_marker)
c1 = t.index("  proxy_delta_summary\n}", c0)
t = t[:c0] + NEW_RESID + t[c1:]

# D) gate python: add rev3 proxy fields + reason
old_gate = '''proxy = json.load(open(os.path.join(o, "proxy-summary.json"), encoding="utf-8"))
proxy_status = proxy.get("status", "INCOMPLETE")'''
new_gate = '''proxy = json.load(open(os.path.join(o, "proxy-summary.json"), encoding="utf-8"))
proxy_status = proxy.get("status", "INCOMPLETE")
proxy_reason = proxy.get("status_reason", "")
proxy_ident = proxy.get("identity", {})'''
assert t.count(old_gate) == 1
t = t.replace(old_gate, new_gate)
old_res = '''res = {"checks": checks, "core_ok": core_ok, "built_image_id": "sha256:" + bid if bid else "", "build_output_image_id": out_id,
       "proxy_summary_status": proxy_status, "proxy_delta_lines": proxy.get("delta_lines"), "proxy_connect_allowed_200": proxy.get("connect_allowed_status200_count"),'''
new_res = '''res = {"checks": checks, "core_ok": core_ok, "built_image_id": "sha256:" + bid if bid else "", "build_output_image_id": out_id,
       "proxy_summary_status": proxy_status, "proxy_status_reason": proxy_reason,
       "proxy_identity_unchanged": proxy_ident.get("identity_unchanged"), "proxy_prefix_consistent": proxy_ident.get("prefix_consistent"),
       "proxy_paired_verified_count": proxy.get("paired_verified_count"), "proxy_unpaired_allowed_count": proxy.get("unpaired_allowed_count"),
       "proxy_delta_lines": proxy.get("delta_lines"), "proxy_connect_allowed_200": proxy.get("connect_allowed_status200_count"),'''
assert t.count(old_res) == 1
t = t.replace(old_res, new_res)
old_note = '''"note": "BUILD_OK = all gate checks (incl. cache_hits_recorded / run_execution_evidence / snapshots_complete / residual 0 / delta proxy PASS) and 0 cache hits; BUILD_OK_WITH_CACHE_HITS = gate passed with cache hits (network_verified=true only when delta proxy PASS; false when NETWORK_NOT_EXERCISED); BUILD_EVIDENCE_GATE_FAILED = any gate check failed or network not verified without cache explanation"}'''
new_note = '''"note": "BUILD_OK = all gate checks (incl. cache_hits_recorded / run_execution_evidence / snapshots_complete / residual 0 / delta proxy PASS with identity+prefix continuity and CONNECT<->connection-end association) and 0 cache hits; BUILD_OK_WITH_CACHE_HITS = gate passed with cache hits (network_verified=true only when delta proxy PASS; false when NETWORK_NOT_EXERCISED); BUILD_EVIDENCE_GATE_FAILED = any gate check failed, proxy INCOMPLETE/FAIL/ASSOCIATION_UNVERIFIED, or network not verified without cache explanation"}'''
assert t.count(old_note) == 1
t = t.replace(old_note, new_note)

# E) build-result lines: add proxy_status_reason / paired / identity
old_br = '''  echo "proxy_delta_lines=$DLINES"
  echo "network_verified=$NETV"'''
new_br = '''  echo "proxy_delta_lines=$DLINES"
  echo "proxy_status_reason=$(python3 -c "import json;print(json.load(open('$OUT/proxy-summary.json')).get('status_reason',''))" 2>/dev/null || echo '')"
  echo "proxy_paired_verified=$(python3 -c "import json;print(json.load(open('$OUT/proxy-summary.json')).get('paired_verified_count'))" 2>/dev/null || echo '')"
  echo "network_verified=$NETV"'''
assert t.count(old_br) == 1
t = t.replace(old_br, new_br)

p.write_bytes(t.encode("utf-8"))
print("patched", p.name, len(t.encode("utf-8")), hashlib.sha256(t.encode("utf-8")).hexdigest())
