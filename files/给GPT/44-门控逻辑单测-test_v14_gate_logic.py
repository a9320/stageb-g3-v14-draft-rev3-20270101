# -*- coding: utf-8 -*-
"""test_v14_gate_logic.py — rev3 runtime tests for the embedded evidence-gate python blocks of g3_build_v14.sh
(extracted verbatim from the script; run with Windows Python -I; NO WSL, NO Docker, NO build, NO state change).
Covers GPT建议139 P0-1 (identity/continuity + CONNECT<->connection-end association) and P0-2 (snapshot content
validation + residual UNKNOWN on unparsed lines)."""
import hashlib, json, pathlib, re, shutil, subprocess, sys, tempfile
sys.stdout.reconfigure(encoding="utf-8")
EV = pathlib.Path(r"D:/desk-top/NVIDIA DGX Spark黑客松/ic27-tmp/g3-r3-20270101")
SCRIPT = EV / "scripts/g3_build_v14.sh"
DRY = EV / "_gateB-helper/precheck-v14-dryrun-20270101T222826/sb/out"
OUT_TXT = EV / "_gateB-helper/v14_gate_logic_tests.out.txt"
src = SCRIPT.read_text(encoding="utf-8")
blocks = re.findall(r"<<'PY'\n(.*?)\nPY\n", src, flags=re.S)
def pick(marker):
    c = [b for b in blocks if marker in b]
    assert len(c) == 1, (marker, len(c))
    return c[0]
PROXY = pick("delta_path, outp, before_p, after_p, logp = sys.argv[1:6]")
SNAP = pick("NETIDS = {")
RESID = pick('"residual_status": "UNKNOWN"')
print("extracted blocks: proxy=%d B snap=%d B resid=%d B" % (len(PROXY), len(SNAP), len(RESID)))
T = pathlib.Path(tempfile.mkdtemp(prefix="v14-gate-test-"))
PASS = 0; FAIL = 0
LOGLINES = []
def ok(name, cond, note=""):
    global PASS, FAIL
    line = ("PASS  " if cond else "FAIL  ") + name + ((" | " + note) if note else "")
    LOGLINES.append(line); print(line)
    if cond: PASS += 1
    else: FAIL += 1
def run(code, *args):
    r = subprocess.run([sys.executable, "-I", "-c", code, *args], capture_output=True, text=True)
    return r.returncode, r.stdout.strip(), r.stderr.strip()
def sha(b): return hashlib.sha256(b).hexdigest()

# ---------- proxy delta fixtures ----------
def proxy_case(name, before, after, delta_lines, expect_status, expect_pairs=None, extra=None):
    d = T / name; d.mkdir(parents=True, exist_ok=True)
    (d / "proxy-before.txt").write_text("\n".join("%s=%s" % kv for kv in before.items()) + "\n", encoding="utf-8")
    (d / "proxy-after.txt").write_text("\n".join("%s=%s" % kv for kv in after.items()) + "\n", encoding="utf-8")
    (d / "proxy-delta.jsonl").write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in delta_lines), encoding="utf-8")
    rc, out, err = run(PROXY, str(d / "proxy-delta.jsonl"), str(d / "proxy-summary.json"), str(d / "proxy-before.txt"), str(d / "proxy-after.txt"), "/fake/proxy.log")
    j = json.loads((d / "proxy-summary.json").read_text(encoding="utf-8")) if (d / "proxy-summary.json").exists() else {}
    good = (rc == 0 and j.get("status") == expect_status and (expect_pairs is None or j.get("paired_verified_count") == expect_pairs))
    if extra: good = good and extra(j)
    ok("proxy %s -> %s" % (name, expect_status), good, "status=%s pairs=%s reason=%s" % (j.get("status"), j.get("paired_verified_count"), str(j.get("status_reason"))[:80]))
    return j
PREF = "line1\n"
PB = {"dev": "10", "ino": "20", "bytes": str(len(PREF.encode())), "lines": "1", "sha256": sha(PREF.encode()), "ts": "2027-01-01T21:37:50.000000+08:00"}
def AFTER(ident="1", prefix="1", dbytes=200, ts="2027-01-01T21:38:00.000000+08:00"):
    return {"dev": "10", "ino": "20", "bytes": str(len(PREF.encode()) + dbytes), "lines": "3", "sha256": "x",
            "prefix_sha256": sha(PREF.encode()), "delta_sha256": "y", "delta_bytes": str(dbytes),
            "identity_unchanged": ident, "prefix_consistent": prefix, "ts": ts}
CONNECT_OK = {"method": "CONNECT", "target": "pypi.org:443", "host": "pypi.org", "port": 443, "decision": "allowed", "status": 200, "ts": "2027-01-01T21:37:55.639570+08:00"}
END_OK = {"event": "relay_error", "target": "pypi.org:443", "idle_timeout": 600.0, "duration_s": 2.502, "bytes_client_to_upstream": 1732, "bytes_upstream_to_client": 13803,
          "error": {"dir": "client_to_upstream", "error": "ConnectionResetError(104, 'Connection reset by peer')"}, "ts": "2027-01-01T21:37:58.153378+08:00"}
j = proxy_case("T1_pass_paired", PB, AFTER(), [CONNECT_OK, END_OK], "PASS", expect_pairs=1,
               extra=lambda j: j["pairs"][0]["pair_delta_s"] < 0.05 and j["pairs"][0]["in_window"] is True and j["pairs"][0]["bytes_upstream_to_client"] == 13803)
proxy_case("T2_identity_changed", PB, AFTER(ident="0"), [CONNECT_OK, END_OK], "INCOMPLETE")
proxy_case("T3_prefix_mismatch", PB, AFTER(prefix="0"), [CONNECT_OK, END_OK], "INCOMPLETE")
a_trunc = AFTER(); a_trunc["bytes"] = "5"; a_trunc["prefix_consistent"] = "0"
proxy_case("T4_truncated", PB, a_trunc, [CONNECT_OK, END_OK], "INCOMPLETE")
proxy_case("T5_no_end_event", PB, AFTER(), [CONNECT_OK], "ASSOCIATION_UNVERIFIED", expect_pairs=0)
proxy_case("T6_no_connect_allowed", PB, AFTER(dbytes=0), [], "NETWORK_NOT_EXERCISED", expect_pairs=0)
EVIL = dict(CONNECT_OK, target="evil.example.com:443", host="evil.example.com")
proxy_case("T7_unexpected_target", PB, AFTER(), [EVIL, dict(END_OK, target="evil.example.com:443")], "FAIL")
END_LATE = dict(END_OK, ts="2027-01-01T21:40:00.000000+08:00", duration_s=2.5)
proxy_case("T8_end_outside_window", PB, AFTER(), [CONNECT_OK, END_LATE], "ASSOCIATION_UNVERIFIED", expect_pairs=0)
END_WRONG = dict(END_OK, duration_s=100.0)
proxy_case("T9_pair_delta_too_large", PB, AFTER(), [CONNECT_OK, END_WRONG], "ASSOCIATION_UNVERIFIED", expect_pairs=0)

# ---------- snapshot / residual fixtures ----------
REQ = ["ss-before", "ss-after", "containers-before", "containers-after", "images-before", "images-after", "df-before", "df-after"]
SS_OK = "Netid  State   Recv-Q  Send-Q  Local Address:Port  Peer Address:Port  Process\n" \
        "tcp    LISTEN  0       5       127.0.0.1:18080     0.0.0.0:*          users:((\"python3\",pid=1442,fd=3))\n"
def snap_dir(name, mutate=None):
    d = T / ("snap-" + name); d.mkdir(parents=True, exist_ok=True)
    for n in REQ:
        if n.startswith("ss-"): txt = SS_OK
        elif n.startswith("containers-"): txt = (DRY / "daemon-ps.txt").read_text(encoding="utf-8")
        elif n.startswith("images-"): txt = (DRY / "daemon-images.txt").read_text(encoding="utf-8")
        else: txt = (DRY / "daemon-df.txt").read_text(encoding="utf-8")
        err = ""
        if mutate and n in mutate:
            m = mutate[n]; txt = m.get("txt", txt); err = m.get("err", "")
        (d / (n + ".txt")).write_text(txt, encoding="utf-8")
        (d / (n + ".err")).write_text(err, encoding="utf-8")
        (d / (n + ".rc")).write_text("0\n", encoding="utf-8")
    rc, out, e = run(SNAP, str(d), str(d / "snapshot-status.json"))
    j = json.loads((d / "snapshot-status.json").read_text(encoding="utf-8"))
    return d, j, rc, out
d, j, rc, out = snap_dir("valid")
ok("snap T10 valid fixtures -> all_ok", rc == 0 and j["all_ok"] is True and all(j["snapshots"][n]["content_ok"] for n in REQ), out)
BAD_CONT = "CONTAINER ID   IMAGE   COMMAND   CREATED   STATUS   PORTS   NAMES\nGARBAGE LINE WITHOUT ID\n"
d, j, rc, out = snap_dir("containers_bad", {"containers-before": {"txt": BAD_CONT}})
ok("snap T11 containers malformed data line -> not ok", j["all_ok"] is False and j["snapshots"]["containers-before"]["ok"] is False and j["snapshots"]["containers-before"]["bad_lines"] == 1, j["snapshots"]["containers-before"].get("reason"))
d, j, rc, out = snap_dir("stderr", {"containers-after": {"err": "WARNING: something odd\n"}})
ok("snap T12 rc=0 but stderr nonempty -> not ok", j["all_ok"] is False and j["snapshots"]["containers-after"]["ok"] is False and "stderr_nonempty" in j["snapshots"]["containers-after"]["reason"], j["snapshots"]["containers-after"].get("reason"))
BAD_IMG = "REPOSITORY   TAG   DIGEST   IMAGE ID   CREATED   SIZE\npython   <none>   not-a-sha   whatever   2 weeks ago   84MB\n"
d, j, rc, out = snap_dir("images_bad", {"images-after": {"txt": BAD_IMG}})
ok("snap T13 images malformed row -> not ok", j["all_ok"] is False and j["snapshots"]["images-after"]["ok"] is False, j["snapshots"]["images-after"].get("reason"))
DF_BAD = (DRY / "daemon-df.txt").read_text(encoding="utf-8").replace("Build cache usage:", "Build cache usage (renamed):")
d, j, rc, out = snap_dir("df_bad", {"df-before": {"txt": DF_BAD}})
ok("snap T14 df missing section -> not ok", j["all_ok"] is False and j["snapshots"]["df-before"]["ok"] is False, j["snapshots"]["df-before"].get("reason"))
SS_BAD = "Netid  State   Recv-Q  Send-Q  Local Address:Port  Peer Address:Port  Process\nthis is not an ss row\n"
d, j, rc, out = snap_dir("ss_bad", {"ss-after": {"txt": SS_BAD}})
ok("snap T15 ss malformed row -> not ok", j["all_ok"] is False and j["snapshots"]["ss-after"]["ok"] is False and j["snapshots"]["ss-after"]["bad_lines"] == 1, j["snapshots"]["ss-after"].get("reason"))

def resid_case(name, before_ps, after_ps, expect_status, expect_resid):
    d, j, rc, out = snap_dir(name, {"containers-before": {"txt": before_ps}, "containers-after": {"txt": after_ps}})
    rc2, out2, e2 = run(RESID, str(d), str(d / "residual-containers.json"), str(d / "intermediate-containers.txt"))
    r = json.loads((d / "residual-containers.json").read_text(encoding="utf-8"))
    good = (rc2 == 0 and r.get("residual_status") == expect_status and r.get("residual_containers") == expect_resid)
    ok("resid %s -> %s" % (name, expect_status), good, "residual=%s reason=%s" % (r.get("residual_containers"), str(r.get("reason"))[:80]))
    return d, r
HDR_PS = "CONTAINER ID   IMAGE   COMMAND   CREATED   STATUS   PORTS   NAMES\n"
CID = "a" * 64
ROW = CID + "   sha256:7daf79ce8585   \"/bin/sh -c x\"   1 minute ago   Exited (1) 1 second ago   name1"
resid_case("R1_zero", HDR_PS, HDR_PS, "OK", 0)
resid_case("R2_one_residual", HDR_PS, HDR_PS + ROW + "\n", "OK", 1)
resid_case("R3_before_malformed", HDR_PS + "GARBAGE\n", HDR_PS, "UNKNOWN", None)
# defense in depth: snapshot-status says ok/content_ok but file has a bad line -> ids() must report UNKNOWN
d, j, rc, out = snap_dir("R4_ids_bad")
(d / "containers-before.txt").write_text(HDR_PS + "not-a-container-row\n", encoding="utf-8")
rc2, out2, e2 = run(RESID, str(d), str(d / "residual-containers.json"), str(d / "intermediate-containers.txt"))
r = json.loads((d / "residual-containers.json").read_text(encoding="utf-8"))
ok("resid R4_ids_bad (unparsed line despite ok snapshot) -> UNKNOWN", r.get("residual_status") == "UNKNOWN" and r.get("residual_containers") is None, str(r.get("reason"))[:80])

print("----")
print("TESTS_PASS=%d TESTS_FAIL=%d TOTAL=%d" % (PASS, FAIL, PASS + FAIL))
OUT_TXT.write_text("\n".join(["# v14 rev3 gate-logic tests (Windows Python -I; no WSL/Docker/build; blocks extracted from g3_build_v14.sh)",
                               "script_sha256=" + hashlib.sha256(SCRIPT.read_bytes()).hexdigest(),
                               "blocks: proxy=%d snap=%d resid=%d" % (len(PROXY), len(SNAP), len(RESID))]
                              + LOGLINES
                              + ["----", "TESTS_PASS=%d TESTS_FAIL=%d TOTAL=%d" % (PASS, FAIL, PASS + FAIL)]) + "\n", encoding="utf-8")
shutil.rmtree(T, ignore_errors=True)
sys.exit(1 if FAIL else 0)
