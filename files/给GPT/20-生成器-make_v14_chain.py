# -*- coding: utf-8 -*-
"""make_v14_chain.py — regenerate the v1.4 DRAFT SHA binding chain (draft only: never freezes, never authorizes):
scripts -> v14-script-sha256.txt -> taskbook (make_v14.py embeds script + manifest SHAs) -> v14-version-binding.json
-> authorization draft (embeds taskbook/scripts/manifest/binding SHAs)."""
import hashlib, json, pathlib, re, subprocess, sys
sys.stdout.reconfigure(encoding="utf-8")
ROOT = pathlib.Path(r"D:/desk-top/NVIDIA DGX Spark黑客松")
ARENA = ROOT / "假期计划/阿里云Agent攻防挑战赛"
EV = ROOT / "ic27-tmp/g3-r3-20270101"
HERE = pathlib.Path(__file__).parent
TB = ARENA / "外部Docker试跑-阶段B-G3-第2题FlagCommand单题任务书-v1.4-草案-20270101.md"
AUTH = ARENA / "G3-r3-S06-v1.4续执行授权文本-草案-20270101.md"
SHA_SET = EV / "00-precheck/v14-script-sha256.txt"
BIND = EV / "00-precheck/v14-version-binding.json"
SCRIPTS = ["g3_driver_v14.py", "g3_build_v14.sh", "g3_s06_precheck_v14.sh"]

def sha(p): return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
def rep(s, old, new):
    n = s.count(old)
    assert n == 1, (n, old[:60])
    return s.replace(old, new)

# 1. manifest (relative to EV; LF only)
man = "".join("%s  scripts/%s\n" % (sha(EV / "scripts" / f), f) for f in SCRIPTS)
SHA_SET.write_bytes(man.encode("utf-8"))
print("manifest", sha(SHA_SET))

# 2. taskbook (embeds script + manifest SHAs; deterministic)
r = subprocess.run([sys.executable, "-X", "utf8", str(HERE / "make_v14.py")], capture_output=True, cwd=str(HERE))
print(r.stdout.decode("utf-8", "replace").strip()[-300:])
assert r.returncode == 0, r.stderr.decode("utf-8", "replace")
new_tb = sha(TB)

# 3. binding
def rd(p):
    return pathlib.Path(p).read_text(encoding="utf-8", errors="replace")
EVJ = json.loads(rd(EV / "00-precheck/gateB-pre-s00/isolation-recovery-eventD-20270101T213710/isolation-recovery-event-D.json"))
EVJ_RC = json.loads(rd(EV / "00-precheck/gateB-pre-s00/isolation-recovery-eventD-20270101T213710/isolation-recovery-event-D-recheck.json"))
P2R = json.loads(rd(EV / "03-image/probe-legacy-p2-retry-20270101T213753/probe-result.json"))
DRY = sorted(p for p in EV.glob("_gateB-helper/precheck-v14-dryrun-*") if p.is_dir())
dry_dir = DRY[-1] if DRY else None
dry_txt = rd(dry_dir / "sb/out/precheck-v14.txt") if dry_dir and (dry_dir / "sb/out/precheck-v14.txt").exists() else ""
dry_fails = sorted(l.split()[1] for l in dry_txt.splitlines() if l.startswith("FAIL"))
dry_json = json.loads(rd(dry_dir / "sb/out/precheck-v14.json")) if dry_dir and (dry_dir / "sb/out/precheck-v14.json").exists() else {}
# clean baseline dry-run: the last dir whose FAIL set is exactly [核验1] (before the rp_filter drift event E)
clean_dir = None
for d_ in DRY:
    tx = rd(d_ / "sb/out/precheck-v14.txt")
    if sorted(l.split()[1] for l in tx.splitlines() if l.startswith("FAIL")) == ["核验1"]:
        clean_dir = d_
clean_txt = rd(clean_dir / "sb/out/precheck-v14.txt") if clean_dir else ""
clean_json = json.loads(rd(clean_dir / "sb/out/precheck-v14.json")) if clean_dir and (clean_dir / "sb/out/precheck-v14.json").exists() else {}
test_out = EV / "_gateB-helper/isolation_verify_awk_tests.out.txt"
test_txt = rd(test_out) if test_out.exists() else ""
EVT_E = "00-precheck/gateB-pre-s00/isolation-drift-eventE-20270101T222843"
evt_e_json = json.loads(rd(EV / EVT_E / "isolation-drift-event-E.json")) if (EV / EVT_E / "isolation-drift-event-E.json").exists() else {}

bind = {
  "schema_version": "g3-v14-script-binding-v1",
  "run_id": "g3-r3-20270101",
  "base_taskbook": "v1.3-FINAL",
  "base_taskbook_sha256": "049f37bea1c1626f78e1649c31f0fc0674286c9061e30d7480ccffd4e5f804d6",
  "new_taskbook": "v1.4-DRAFT",
  "new_taskbook_file": TB.name,
  "new_taskbook_sha256": new_tb,
  "authorization_scope": "S06_ONE_ATTEMPT_ONLY",
  "builder": {
    "type": "legacy",
    "env": {"DOCKER_BUILDKIT": "0"},
    "command": "timeout --signal=TERM --kill-after=45s 10740s env DOCKER_BUILDKIT=0 docker build --network=host --build-arg HTTP_PROXY=http://127.0.0.1:18080 --build-arg HTTPS_PROXY=http://127.0.0.1:18080 --build-arg NO_PROXY=localhost,127.0.0.1 -f \"$EV/04-compose/Dockerfile.effective\" -t bench-pilot-flagcmd/web_flag:g3 /root/g3-r3/build-context/",
    "network_flag_scope": "--network string  Set the networking mode for the RUN instructions during build (default \"default\")",
    "uses_buildx": False,
    "uses_allow_flag": False,
    "uses_load_flag": False,
    "entitlement": "not_applicable_legacy_builder",
    "measured_evidence": {
      "P1": {"evidence_dir": "03-image/probe-legacy-20270101T211838", "rc": 0, "elapsed_s": 1.34, "inspect_rc": 0, "result": "PASS",
             "note": "minimal smoke Dockerfile (RUN echo LEGACY_OK); Successfully built 200f11e191ad"},
      "P2_first_run": {"evidence_dir": "03-image/probe-legacy-20270101T211838", "rc": 1, "elapsed_s": 10.9, "result": "FAIL",
                       "cause": "rp_filter all=2 before P2 (precondition check missing); proxy upstream_error TimeoutError -> 502; leftover intermediate container 1ebea43c7e05 (removed later under GPT136 authorization)"},
      "P2_retry": {"evidence_dir": "03-image/probe-legacy-p2-retry-20270101T213753", "ts": P2R.get("ts"), "rc": P2R.get("build_rc"), "elapsed_s": P2R.get("elapsed_s"),
                   "isolation_before": P2R.get("isolation_before"), "proxy_lines_before": P2R.get("proxy_lines_before"), "proxy_lines_after": P2R.get("proxy_lines_after"),
                   "proxy_delta_pypi": P2R.get("proxy_delta_pypi"), "proxy_delta_allowed": P2R.get("proxy_delta_allowed"), "proxy_delta_upstream_error": P2R.get("proxy_delta_upstream_error"),
                   "cleanup_ok": P2R.get("cleanup_ok"), "baseline_ok": P2R.get("baseline_ok"), "P2_PASS": P2R.get("P2_PASS"), "result": "PASS"},
      "limits": [
        "probe Dockerfiles are minimal smoke/proxy probes, NOT the full G3 Dockerfile.effective build evidence and NOT S06 pass evidence",
        "legacy builder is marked DEPRECATED in Docker 29.10.2 (warning in output is expected)",
        "legacy builder has no BuildKit features (--mount/--secret/--ssh/RUN --network/heredoc); Dockerfile.effective verified classic syntax",
        "legacy builder --network=host applies to RUN instructions (not buildx --allow network.host)",
        "cache/failure/intermediate-container semantics differ from BuildKit (see evidence_requirements)"
      ]
    }
  },
  "scripts": {f: {"file": "scripts/" + f, "sha256": sha(EV / "scripts" / f)} for f in SCRIPTS},
  "script_manifest": {"file": "00-precheck/v14-script-sha256.txt", "sha256": sha(SHA_SET)},
  "v13_frozen_scripts": {
    "g3_driver_v13.py": "9255b9f1dd768e04e8d22dd5f2d00e9e39a40abcf5b02a296ef9f156c8e60f15",
    "g3_build_v13.sh": "47c1d965c23e7d7558495467898124340acfbbfd284af40e638c338bf6c64257",
    "g3_s06_precheck_v13.sh": "7ce82e2f7aa918cd23504e3eb0b912b7084c7e84daba5553cc3eac7f50891d87"
  },
  "original_scripts": {
    "g3_driver.py": "6fb08a1d7314df203ccfa569faa710b83a569b77f8073291ad7214c72ff0e2c2",
    "g3_build.sh": "d8307cd9331ecdee646d1f4b9ff7547c57480ea6e068613f7059bd6575fa3719"
  },
  "s06_v14_parameters": {
    "scope_unit": "g3-06-build-v14",
    "os_RuntimeMaxSec": 10800,
    "build_timeout_s": 10740,
    "term_then_kill_after_s": 45,
    "scope_margin_s": 60,
    "keepalive_min_remaining_s": 10920
  },
  "evidence_requirements": {
    "output_dir": "03-image/build-v14",
    "precheck_output_dir": "03-image/build-v14-precheck",
    "required_files": [
      "build.log", "build_rc.txt", "build-timing.txt", "build-output-summary.json", "cache-notes.txt",
      "legacy-build-help.txt", "builder-evidence.txt", "containers-before.txt", "containers-after.txt",
      "residual-containers.json", "intermediate-containers.txt", "images-before.txt", "images-after.txt",
      "df-before.txt", "df-after.txt", "ss-before.txt", "ss-after.txt", "ss-diff.txt",
      "post-build-reconcile.txt", "proxy-summary.json", "build-result.txt",
      "proxy-before.txt", "proxy-before.lines", "proxy-delta.jsonl", "snapshot-status.json",
      "containers-before.rc", "containers-after.rc", "images-before.rc", "images-after.rc",
      "df-before.rc", "df-after.rc", "ss-before.rc", "ss-after.rc"
    ],
    "success_extra_files": ["built-image-id.txt", "build-evidence-gate.json", "03-image/image-inspect/image-inspect-web_flag.json"],
    "failure_extra_files": ["partial-image.txt"],
    "success_verdicts": ["BUILD_OK", "BUILD_OK_WITH_CACHE_HITS"],
    "failure_verdicts": ["BUILD_FAILED rc=<n>", "BUILD_TIMEOUT rc=124", "BUILD_TIMEOUT_KILL rc=137", "BUILD_EVIDENCE_GATE_FAILED", "BLOCKED_ENV"],
    "success_gate_checks": [
      "image_inspect_ok", "build_output_successfully_built_present", "image_id_prefix_match",
      "successfully_tagged_target", "steps_seen_ge_1", "run_execution_evidence", "snapshots_complete",
      "residual_containers_zero_on_success", "cache_hits_recorded", "network_evidence_ok"
    ],
    "proxy_delta": {
      "mode": "delta-only + identity/continuity + CONNECT<->connection-end association (GPT建议138 P0-1 + GPT建议139)",
      "before": "proxy-before.txt (+ proxy-before.bytes/lines): dev / ino / bytes / lines / sha256 / ts / last complete record BEFORE the build",
      "after": "proxy-after.txt: dev / ino / bytes / lines / sha256 / prefix_sha256 / delta_sha256 / delta_bytes / identity_unchanged / prefix_consistent / ts",
      "delta": "proxy-delta.jsonl = bytes > before_bytes (tail -c +$((before_bytes+1))); proxy-prefix.bin = first before_bytes bytes",
      "continuity": "identity_unchanged (dev+ino same) AND after_bytes>=before_bytes AND prefix_consistent (prefix sha256 == before sha256); otherwise INCOMPLETE (rotation/replacement/truncation/rewrite never PASS)",
      "association": "each allowed CONNECT status=200 (target in allowlist) is paired with a connection-end event (normal_eof/idle_timeout_close/relay_error) of the same target when |(end_ts - duration_s) - connect_ts| <= 5s and connect_ts/end_ts inside [before_ts, after_ts+1s]; pair_delta_s, end_event, bytes_client_to_upstream, bytes_upstream_to_client, in_window recorded",
      "judge": "proxy-summary.json mode=delta: before/after metadata missing or continuity failed or unparseable delta -> INCOMPLETE; unexpected target -> FAIL; no CONNECT decision=allowed status=200 in delta -> NETWORK_NOT_EXERCISED (never PASS); allowed CONNECT present but none paired/verified -> ASSOCIATION_UNVERIFIED (never PASS); PASS requires >=1 paired verified CONNECT allowed status=200 with targets in BUILD allowlist; history (e.g. P2 probe records) can NEVER satisfy the gate and other proxy requests can never turn NETWORK_NOT_EXERCISED into PASS",
      "cache_boundary": "if all network RUN steps are cached -> NETWORK_NOT_EXERCISED; BUILD_OK_WITH_CACHE_HITS allowed only with cache_hit_lines>0 and network_verified=false (must not claim the network link was verified by this S06); NETWORK_NOT_EXERCISED with cache_hit_lines==0 -> BUILD_EVIDENCE_GATE_FAILED"
    },
    "snapshot_status": {
      "required": ["ss-before", "ss-after", "containers-before", "containers-after", "images-before", "images-after", "df-before", "df-after"],
      "each": "output .txt + exit code .rc + stderr .err; snapshot-status.json validates rc==0, non-empty, stderr EMPTY (rc=0 with stderr non-empty -> stderr_nonempty fail), header and per-line content (GPT建议139): containers rows ^[0-9a-f]{12,64}\\s+\\S+ (bad_lines recorded, never silently skipped); images rows >=6 fields + sha256:; df four sections + headers/rows; ss rows Netid + >=5 fields; all_ok",
      "fail_closed": "any capture failure/timeout/format anomaly/content parse failure/stderr non-empty -> snapshots_complete=false; invalid container snapshots or unparsed container lines -> residual_status=UNKNOWN, residual_containers=null (NEVER 0) -> BUILD_EVIDENCE_GATE_FAILED"
    },
    "cache_semantics": "legacy layer cache hits are reported as `Using cache` lines; cache_hit_lines / cache_hit_steps / run_steps_total / run_steps_cached / run_not_executed_steps are recorded; a cache hit is NOT a from-scratch verification (BUILD_OK_WITH_CACHE_HITS); BuildKit 'Build cache' in docker system df is a different cache store and only recorded for resources; no prune/clean",
    "network_scope_evidence": [
      "precheck builder-check.txt: --network string  Set the networking mode for the RUN instructions during build",
      "build builder-evidence.txt: network_flag_scope line; buildkit_env=0; buildx_used=false",
      "build.log: Step N/M and Running in <container> lines; run_steps_* recorded",
      "proxy-delta.jsonl + proxy-summary.json: delta-only CONNECT decisions allowed status=200 with targets in BUILD allowlist; status=PASS (or NETWORK_NOT_EXERCISED with cache hits -> network_verified=false)"
    ],
    "failure_semantics": {
      "rc_124": "BUILD_TIMEOUT rc=124 (TERM at 10740s; KILL after 45s -> rc=137 -> BUILD_TIMEOUT_KILL rc=137)",
      "rc_other": "BUILD_FAILED rc=<n>",
      "partial_image": "partial-image.txt: partial_image_tag_present true/false + partial_image_id; never removed",
      "residual_containers": "residual-containers.json + intermediate-containers.txt: new containers after build (legacy intermediate containers); recorded only, never removed/pruned; snapshot invalid -> residual_status=UNKNOWN (never 0)",
      "evidence_gate": "rc=0 but any core gate check fails or network evidence not satisfied -> BUILD_EVIDENCE_GATE_FAILED, exit 1",
      "prebuild_block": "precheck failed / Dockerfile.effective missing / build-context missing -> block() writes structured BUILD_RESULT=BLOCKED_ENV + post_reconcile",
      "no_cleanup": "never auto prune/rm/rmi; failure scene preserved"
    }
  },
  "historical_attempts": [
    "attempt1: STOPPED:OP_ZOMBIE_DETECTED",
    "attempt2: BUILD_FAILED rc=124",
    "attempt3: BUILD_FAILED rc=124",
    "v1.3: NOT AUTHORIZED / NOT EXECUTED (entitlement R-D BLOCKED_ENV; precheck 5b)"
  ],
  "gpt_rulings": [
    "GPT建议127 (S06 blocked ruling; direction A)",
    "GPT建议128 (v1.3 S06 revision spec)",
    "GPT建议129 (rev2 targeted fix: P0-1/P0-2/P0-3 + P1-1..P1-8; draft resubmitted, not frozen)",
    "GPT建议130 (rev3: entitlement R-A rejected / R-D adopted = BLOCKED_ENV in current env; new keepalive 21600 s approved once; isolation recovery approved once; driver scope-stop confirmation; S06 build NOT approved; submit rev3 freeze candidate)",
    "GPT建议131 (rev3 final review NEEDS SMALL REVISION: R4-01 gpt_rulings array + semantic checks; R4-02 atomic observer summary sealing; R4-03 §3.9 one-time isolation authorization consumed; R4-04 regenerate SHA chain/auth draft/mech report; docker-container builder creation NOT approved; keepalive 4476 no renewal, natural expiry)",
    "GPT建议132 (rev4 review NEEDS SMALL REVISION: R5-01 unify §2.2/§3.8/§3.9 isolation-recovery authorization semantics; R5-02 directory fsync failure semantics + test; event C isolation recovery approved once as independent one-time authorization and executed; entitlement R-D, no builder, keepalive no renewal, S06 NOT AUTHORIZED; submit new freeze candidate after rev5)",
    "GPT建议133 (rev5 final freeze review CONTENT REVIEW PASSED: R5-01/R5-02 PASS; event C isolation recovery record passed (authorization consumed); 核验4b fail-closed accepted; rev5 approved for FINAL file name + SHA backfill and freeze archive; FINAL only fixes the taskbook version, NOT an S06 authorization; entitlement R-D BLOCKED_ENV, no builder, keepalive 4476 no renewal, S06 NOT AUTHORIZED, S07-S13 NOT STARTED)",
    "GPT建议135 (P2 execution audit correction: rp_filter not checked before P2 = process defect; two-segment chain distinction; timeline 21:18:54 vs 21:18:59.083; audit of all WSL commands 20:30-21:18; facts vs UNKNOWN for Ubuntu start source; preserve residual resources)",
    "GPT建议136 (approved Phase A one-time isolation recovery event D + Phase B conditional single P2 retry; helper first step = isolation assertion; P2 success = rc=0 + proxy.log pypi request + decision allowed + no upstream_error/502 + cleanup & baseline; docker rm 1ebea43c7e05 authorized; v1.4 on hold until P2; S06 NOT AUTHORIZED; B NOT AUTHORIZED)",
    "GPT建议137 (P2 retry PASS accepted; event D verify-script bug correction conditionally accepted - original JSON ten_items_pass=false must stay unchanged; awk boundary fix + at least two test classes required (normal IPv6 section end parses only that section; missing/unexpected separator must fail-closed); v1.4 revision APPROVED as ONE complete revision: §5.2 DOCKER_BUILDKIT=0 docker build --network=host, §7.2 legacy builder path/measured evidence/limits, precheck 5b legacy read-only availability, evidence fields for legacy output/image ID/cache/failure semantics, version binding builder type/command/evidence, auth draft taskbook name/SHA/scope, SHA chain recalculated; focus: (1) success/failure/timeout/partial image/intermediate-container residual evidence, not just a renamed flag, (2) cache semantics recorded and not treated as full build verification, (3) --network=host scope actually applies to RUN, (4) check other implicit BuildKit dependencies (precheck/output parsing/failure cleanup/image inspect/evidence/S07-S13 linkage); S06 stays STOPPED until v1.4 review, freeze and new authorization; event D one-time isolation recovery authorization consumed)",
    "GPT建议138 (v1.4 draft review NEEDS SMALL REVISION: main design passed - legacy builder route/timeout budget/BuildKit dependency cleanup/cache classification/failure scene preservation/event D parser/version binding PASS; evidence gate fixes required: P0-1 proxy summary delta-only per this build (before/after offset, delta judged only, CONNECT allowed status=200 in allowlist, connection-end events+bytes, history P2 records can never satisfy the gate, NETWORK_NOT_EXERCISED when no request and cache boundary -> BUILD_OK_WITH_CACHE_HITS with network_verified=false), P0-2 resource snapshots fail-closed (containers/images/df/ss save exit code, validate format/header; failure/timeout/format anomaly -> residual UNKNOWN never 0 -> BUILD_EVIDENCE_GATE_FAILED), P1-1 cache_hits_recorded in success gate, P1-2 running_in_count/RUN execution evidence in gate, P1-3 build-context check moved to precheck + structured BLOCKED_ENV on all pre-build branches, P1-4 unify entry description (driver -> build script -> precheck), P1-5 correct distro-constraint wording (4b pre-start snapshot not continuous; stopped distro does not restore shared params; 核验4 live params are the admission basis); event D verify fix ACCEPTED; keepalive record ACCEPTED (clock-domain difference unexplained; runtime fresh check authoritative); S12/S13 NOT modified now, kept as downstream blocker before S07-S13 authorization; v1.4 FINAL freeze NOT approved; S06 NOT AUTHORIZED)",
    "GPT建议139 (v1.4 rev2 review NOT APPROVED for final freeze: taskbook main body + legacy builder route PASS; P1-1..P1-5 PASS (P1-2 note: RUN execution or cache evidence does not prove all RUN executed this time; keep run_steps_total/run_steps_cached/run_not_executed_steps; do not describe BUILD_OK_WITH_CACHE_HITS as full from-scratch verification); P0-1 proxy delta evidence NEEDS HARDENING: file identity recorded but continuity not verified (rotation/replacement/truncation could yield a seemingly valid delta) + proxy requests not sufficiently associated with this build's RUN; required: record dev/ino/bytes/lines/sha256 before, re-collect after, verify identity unchanged and before-bytes prefix consistent, rotation/replacement/truncation/prefix mismatch -> INCOMPLETE; at least pair connection-end events with allowed CONNECT records and record bytes; unassociated requests must not count as RUN network verification; NETWORK_NOT_EXERCISED can never be replaced by history P2 or other proxy requests; P0-2 snapshot content completeness NEEDS HARDENING: rc/non-empty/header/UNKNOWN done but ids() silently ignores malformed lines (could compute residual 0 from incomplete list); required: per-line validation of container snapshots (non-empty data lines must match format, no silent skip), content structure validation for images/df/ss, explicit handling of rc=0 with stderr anomalies, any unparseable content -> snapshots_complete=false and residual UNKNOWN; event E: NO new isolation recovery authorization and NO new keepalive approved this round (root cause UNKNOWN; first do read-only source investigation; do not run recovery, do not start new keepalive, do not re-run precheck to bypass BLOCKED_ENV, do not start S06; if recovery later confirmed necessary submit a separate authorization bound to script SHA 63eac81f...); S12/S13 downstream blocker CONFIRMED kept (joint review must check S06 output vs S12 input fields, image ID source/consistency, report interpretation for failure/partial image/cache hits, S13 recognizing delta proxy evidence, compatibility boundary with old evidence dirs); ZCode to do a small revision on P0-1/P0-2 only, not rewrite v1.4, not modify v1.3 FINAL/event D original record/historical evidence/S12/S13; regenerate SHA chain/binding/mech report and submit complete rev3 package for final review)"
  ],
  "status": "DRAFT_NOT_FROZEN_NOT_AUTHORIZED",
  "revision": "v1.4 draft rev3 (GPT建议137 + GPT建议138 + GPT建议139 small revisions): S06 legacy builder DOCKER_BUILDKIT=0 docker build --network=host; new scripts g3_driver_v14.py / g3_build_v14.sh / g3_s06_precheck_v14.sh; GPT138: delta-only proxy evidence gate, fail-closed snapshot status, cache_hits_recorded + run_execution_evidence in gate, build-context in precheck 5b, structured BLOCKED_ENV pre-build branches, unified entry, distro wording; GPT139: proxy.log identity/continuity (dev/ino/bytes/sha256/prefix) + CONNECT<->connection-end association (pair window + bytes; ASSOCIATION_UNVERIFIED never PASS) + snapshot per-line content validation + stderr handling; v1.3 FINAL and all historical evidence read-only; not frozen, not authorized",
  "historical_v13_files": {
    "taskbook": "外部Docker试跑-阶段B-G3-第2题FlagCommand单题任务书-v1.3-FINAL-20270101.md",
    "taskbook_sha256": "049f37bea1c1626f78e1649c31f0fc0674286c9061e30d7480ccffd4e5f804d6",
    "script_manifest": "00-precheck/v13-script-sha256.txt",
    "script_manifest_sha256": "97aa0d860876bbf42de4f445dcba1c4be74e2629883f328fbace78ae8ee2863b",
    "version_binding": "00-precheck/v13-version-binding.json",
    "version_binding_sha256": "cc26f296aef6d1e14d143b7144baf2cd355f49d4140270fb2411906300f7796d",
    "entitlement_rule": "00-precheck/v13-entitlement-evidence-rule.json",
    "entitlement_rule_sha256": "9edea9a51e1490e70a48d404c74fcf8c7c8061a71de4665c4897b957f9738374",
    "note": "read-only; v1.4 does not read the entitlement rule (legacy builder has no entitlement concept)"
  },
  "keepalive_identity_record": {
    "tag": "g3-r3-keepalive-v13-20270101", "pid": 4476, "cmdline": "g3-r3-keepalive-v13-20270101 21600",
    "starttime_ticks_field22": 1121920, "ppid_at_record": 4458, "ppid_settled_expected": 4454,
    "start_wall_clock": "2027-01-01T18:10:33+0800", "expires": "2027-01-02T00:10:33+0800", "duration_s": 21600,
    "min_remaining_s": 10920, "authority": "GPT建议130 ②/六-B (approved once)",
    "record_file": "00-precheck/gateB-pre-s00/keepalive-v13-20270101T181033/keepalive-v13.json",
    "single_instance": True, "no_renew_no_restart_no_second_instance": True,
    "observation_dryrun": "precheck v14 dry-run: keepalive PASS remain_s=12590 at 2027-01-01T21:51:21+08:00 (uptime-based formula; WSL VM uptime differs from wall clock: uptime 20249 s at 21:51:40 vs wall start 18:10:33; ps ELAPSED=9029 s; formula unchanged from v1.3)",
    "gpt138_ruling": "record ACCEPTED; clock-domain difference (wall 18:10:33 vs uptime-derived 19:21:11) marked as unexplained; recorded 00:10:33 expiry cannot alone prove remaining validity; at S06 execution the fresh identity check + remaining computation is authoritative; <10920 s -> BLOCKED_ENV; no renew/restart/second instance; new keepalive requires separate authorization"
  },
  "isolation_recovery_record": {
    "authority": "GPT建议130 六-A (approved once, CONSUMED 2027-01-01 18:09:46; re-running requires new separate authorization - GPT建议131 R4-03)",
    "executed": "2027-01-01T18:09:46+08:00", "script": "/root/g2/g1c_apply_isolation.sh",
    "script_sha256": "63eac81fe33e59e48a44d4b6318081b828aecccf04263e533b94f7bd99e9dcaa",
    "apply_rc": 0, "six_items": "PASS", "rp_filter_all_eth0": "0/0", "consumed": True, "reuse_forbidden": True,
    "evidence_dir": "00-precheck/gateB-pre-s00/isolation-recovery-gpt130-20270101T180946/"
  },
  "isolation_recovery_eventC_record": {
    "event": "isolation-recovery-event-C",
    "authority": "GPT建议132 §二 (independent one-time authorization; separate from GPT130 六-A which is consumed)",
    "executed_at": "2027-01-01T20:30:52+0800",
    "script_sha256": "63eac81fe33e59e48a44d4b6318081b828aecccf04263e533b94f7bd99e9dcaa",
    "apply_rc": 0, "six_items_pass": True, "connectivity_ok": True, "nstat_before": "28", "nstat_after": "28",
    "rp_filter_before": "all=2 eth0=0", "rp_filter_after": "all=0 eth0=0", "consumed": True, "reuse_forbidden": True,
    "aborted_precondition_attempts": ["isolation-recovery-eventC-20270101T202933", "isolation-recovery-eventC-20270101T203031"],
    "note": "aborted before any action (no script executed); evidence dirs kept as history; 六-A evidence untouched",
    "record_file": "00-precheck/gateB-pre-s00/isolation-recovery-eventC-20270101T203051/isolation-recovery-event-C.json"
  },
  "isolation_recovery_eventD_record": {
    "event": EVJ.get("event"),
    "authority": EVJ.get("authority"),
    "executed_at": EVJ.get("executed_at"),
    "script_sha256": EVJ.get("script_sha256"),
    "apply_rc": EVJ.get("apply_rc"),
    "ten_items_pass_original": EVJ.get("ten_items_pass"),
    "ten_items_reasons_original": EVJ.get("ten_items_reasons"),
    "original_record_file": "00-precheck/gateB-pre-s00/isolation-recovery-eventD-20270101T213710/isolation-recovery-event-D.json",
    "original_record_sha256": sha(EV / "00-precheck/gateB-pre-s00/isolation-recovery-eventD-20270101T213710/isolation-recovery-event-D.json"),
    "original_record_unchanged": EVJ.get("ten_items_pass") is False,
    "recheck_file": "00-precheck/gateB-pre-s00/isolation-recovery-eventD-20270101T213710/isolation-recovery-event-D-recheck.json",
    "recheck_sha256": sha(EV / "00-precheck/gateB-pre-s00/isolation-recovery-eventD-20270101T213710/isolation-recovery-event-D-recheck.json"),
    "recheck_items_pass": EVJ_RC.get("recheck_items_pass"),
    "recheck_read_only": EVJ_RC.get("read_only"),
    "recovery_script_rerun": EVJ_RC.get("recovery_script_rerun"),
    "connectivity_ok": EVJ.get("connectivity_ok"),
    "nstat_before": EVJ.get("nstat_before"),
    "nstat_after": EVJ.get("nstat_after"),
    "nstat_ok": EVJ.get("nstat_ok"),
    "consumed": True,
    "reuse_forbidden": True,
    "note": "original verify.txt/JSON recorded ten_items_pass=false because of the verify-script awk boundary bug (IPv6 section stop-pattern '-- rp_filter' precedes the IPv6 section in the snapshot layout); original JSON kept UNCHANGED (never rewritten to true); independent read-only recheck 10/10; GPT137 conditionally accepted this correction"
  },
  "eventD_verify_fix": {
    "lib": "_gateB-helper/g3_isolation_verify_lib.sh",
    "lib_sha256": sha(EV / "_gateB-helper/g3_isolation_verify_lib.sh"),
    "helper_patched": "_gateB-helper/wsl_isolation_recovery_eventD.sh",
    "helper_sha256": sha(EV / "_gateB-helper/wsl_isolation_recovery_eventD.sh"),
    "tests_script": "_gateB-helper/test_g3_isolation_verify_lib.sh",
    "tests_script_sha256": sha(EV / "_gateB-helper/test_g3_isolation_verify_lib.sh"),
    "tests_output": "_gateB-helper/isolation_verify_awk_tests.out.txt",
    "tests_output_sha256": sha(test_out),
    "tests_pass": int(re.search(r"TESTS_PASS=(\d+)", test_txt).group(1)) if "TESTS_PASS=" in test_txt else None,
    "tests_fail": int(re.search(r"TESTS_FAIL=(\d+)", test_txt).group(1)) if "TESTS_FAIL=" in test_txt else None,
    "test_classes": ["normal-end: IPv6 section parsed only (no cross-section lines)", "fail-closed: missing terminator / order anomaly / unexpected terminator / missing header / duplicate header -> FAIL_CLOSED, no section data"],
    "helper_rerun": False,
    "note": "post-event-D tool fix per GPT建议137; the recovery script is NOT re-run (event D authorization consumed)"
  },
  "precheck_dryrun": {
    "latest_dir": str(dry_dir.relative_to(EV)).replace("\\", "/") if dry_dir else None,
    "latest_fail_set": dry_fails,
    "latest_precheck_json": dry_json,
    "clean_baseline_dir": str(clean_dir.relative_to(EV)).replace("\\", "/") if clean_dir else None,
    "clean_baseline_fail_set": sorted(l.split()[1] for l in clean_txt.splitlines() if l.startswith("FAIL")),
    "clean_baseline_precheck_json": clean_json,
    "isolation_drift_eventE_record": {
      "dir": EVT_E,
      "observed_at": evt_e_json.get("observed_at"),
      "finding": evt_e_json.get("finding"),
      "ubuntu_vhdx_mtime": evt_e_json.get("ubuntu_vhdx_mtime"),
      "recovery_applied": evt_e_json.get("recovery_applied"),
      "recovery_authorization": evt_e_json.get("recovery_authorization"),
      "record_file": EVT_E + "/isolation-drift-event-E.json"
    },
    "note": "read-only sandbox dry-run (OUT redirected to /tmp, NOT S06, no scope/watchdog/build/docker mutation). Clean baseline dry-run: 核验5a/5b legacy builder (incl. build-context) PASS, 核验4/4b/keepalive/0/2/3/6 PASS, FAIL set exactly [核验1] (Windows identity file 08-budget/budget-monitor-process-check.json not written before S06; state itself fresh). Latest dry-run was run AFTER environment event E (rp_filter all=2 drift, Ubuntu-24.04 vhdx mtime 21:56:11, in-distro wsl.exe unavailable, keepalive remain < 10920 s) -> FAIL set [核验1, 核验4, keepalive, 核验4b]; no recovery applied (authorizations consumed); S06 stays BLOCKED_ENV/STOPPED"
  },
  "downstream_linkage_findings": {
    "gpt138_ruling": "S12/S13 NOT modified now (GPT建议138 §四); keep §3.10.5 as an explicit downstream blocker; before future S07–S13 authorization, complete a joint review of interface fields, file paths, image ID and report read logic",
    "gpt139_confirmation": "S12/S13 downstream blocker CONFIRMED kept (GPT建议139 §四); joint review must check S06 output fields vs S12 input fields, image ID source and consistency, report interpretation for failure/partial image/cache hits, S13 recognizing delta proxy evidence, compatibility boundary with old evidence directories; path-string change alone is not sufficient",
    "S07": "g3_compose_effective.py: generates Dockerfile.effective + build-context; Dockerfile.effective verified classic syntax; not modified in v1.4",
    "S08": "g3_container_phases.sh: docker run ... bench-pilot-flagcmd/web_flag:g3 (tag created by legacy builder -t); not modified",
    "S12": "g3_engine_stop.sh BUILT_ID_FILE still points to 03-image/build/built-image-id.txt (v1.2 path) while v1.3/v1.4 evidence is under 03-image/build-v13/ / 03-image/build-v14/ -> downstream blocker; must be changed to match v1.4 actual output (03-image/build-v14/built-image-id.txt) before S07-S13 authorization; v1.4 does not modify unauthorized S12",
    "S13_report": "g3_make_report.py reads 03-image/build/build-result.txt and proxy-hosts.json (v1.2 paths); v1.4 writes 03-image/build-v14/build-result.txt and proxy-summary.json (delta semantics) -> downstream blocker; must be revised before S07-S13 authorization",
    "implicit_buildkit_deps_removed_in_v14": ["precheck 5a/5b (buildx inspect / entitlement rule removed from verdict; buildx version informational only)", "build script buildx version/inspect, --allow network.host, --load, entitlement classification removed", "output parsing adapted to legacy builder", "failure cleanup: residual intermediate containers recorded (not removed)", "image inspect unchanged (docker image inspect)", "evidence: proxy-summary.json now delta-only + snapshot-status.json + legacy-specific files added"]
  },
  "gpt138_small_revision": {
    "ruling": "GPT建议138 NEEDS SMALL REVISION (main design passed; evidence gate needed fixes; FINAL freeze not approved; S06 not authorized)",
    "P0_1_proxy_delta": "proxy evidence judged ONLY on delta appended during this build (proxy-before.txt/lines + proxy-delta.jsonl + proxy-summary.json mode=delta); history (P2 probe) can never satisfy the gate; delta must contain CONNECT decision=allowed status=200 with target in BUILD allowlist; connection-end events and byte counts recorded; NETWORK_NOT_EXERCISED (never PASS) when no such request; cache boundary: all network RUN cached -> NETWORK_NOT_EXERCISED -> BUILD_OK_WITH_CACHE_HITS with network_verified=false",
    "P0_2_snapshot_fail_closed": "ss/containers/images/df before/after snapshots save .rc/.err; snapshot-status.json validates rc==0/non-empty/header; capture failure or format anomaly -> snapshots_complete=false; invalid container snapshots -> residual_status=UNKNOWN, residual_containers=null (never 0) -> BUILD_EVIDENCE_GATE_FAILED",
    "P1_1_cache_hits_in_gate": "cache_hits_recorded is part of the success gate (int >= 0; missing/unparseable/negative -> BUILD_EVIDENCE_GATE_FAILED); BUILD_OK only when cache hits reliably confirmed == 0",
    "P1_2_run_execution_in_gate": "run_execution_evidence in gate: running_in_count>=1 or (run_steps_cached>=1 and run_steps_cached<=run_steps_total); run_steps_total/run_steps_cached/run_not_executed_steps recorded",
    "P1_3_build_context_precheck": "build-context existence moved to precheck 5b (build_context_present=true); all pre-build blocking branches (precheck fail / Dockerfile.effective missing / build-context missing) write structured BUILD_RESULT=BLOCKED_ENV via block()",
    "P1_4_entry_unified": "driver calls g3_build_v14.sh; g3_build_v14.sh runs g3_s06_precheck_v14.sh first before any docker build (once, not repeated)",
    "P1_5_distro_wording": "核验4b is a pre-start snapshot, not continuous monitoring; Ubuntu-24.04/docker-desktop Stopped is a necessary condition to reduce concurrent interference; a stopped distro does not mean shared netns params were restored; 核验4 live isolation params are the admission basis; if another distro starts during S06, stop and re-verify",
    "eventD_verify_fix": "ACCEPTED (GPT138 §五)",
    "keepalive": "ACCEPTED record (GPT138 §六): clock-domain difference (wall 18:10:33 vs uptime-derived 19:21:11) marked as unexplained; recorded 00:10:33 expiry cannot alone prove remaining; runtime fresh identity check + remaining computation is authoritative; <10920 s -> BLOCKED_ENV; new keepalive requires separate authorization",
    "S12_S13": "NOT modified now; downstream blocker kept (see downstream_linkage_findings)"
  },
  "gpt139_small_revision": {
    "ruling": "GPT建议139 v1.4 rev2 review: NOT APPROVED for final freeze; P0-1 and P0-2 need hardening; P1-1..P1-5 passed; event E: no recovery/new keepalive; S12/S13 blocker kept",
    "P0_1_identity_continuity": "proxy_before records dev/ino/bytes/lines/sha256/ts/last line; proxy_delta_summary re-collects dev/ino/bytes/lines/sha256 and computes prefix sha256 (proxy-prefix.bin) + byte-offset delta (tail -c +$((before_bytes+1))); identity_unchanged AND after_bytes>=before_bytes AND prefix_consistent required; rotation/replacement/truncation/prefix mismatch/missing metadata -> INCOMPLETE (never PASS)",
    "P0_1_association": "each allowed CONNECT status=200 (allowlist target) paired with same-target connection-end event (normal_eof/idle_timeout_close/relay_error) when |(end_ts-duration_s)-connect_ts| <= 5s and inside [before_ts, after_ts+1s]; pair_delta_s/end_event/bytes recorded; PASS requires >=1 paired verified; allowed CONNECT present but none paired -> ASSOCIATION_UNVERIFIED (never PASS); no allowed CONNECT -> NETWORK_NOT_EXERCISED; history P2 records and other proxy requests can never satisfy or turn into PASS",
    "P0_2_content_validation": "snapshot_status validates per-line content: containers rows ^[0-9a-f]{12,64}\\s+\\S+ (bad_lines recorded, never silently skipped); images rows >=6 fields + sha256:; df four sections + headers/rows; ss rows Netid + >=5 fields; rc=0 with stderr non-empty -> stderr_nonempty fail; any unparseable content -> content_ok=false, snapshots_complete=false; residual ids() also reports UNKNOWN on unparsed lines (never silently skipped); residual UNKNOWN/null never 0",
    "gate_sync": "build-evidence-gate.json + build-result.txt add proxy_status_reason / proxy_identity_unchanged / proxy_prefix_consistent / proxy_paired_verified_count / proxy_unpaired_allowed_count; network_evidence_ok only PASS (paired) or NETWORK_NOT_EXERCISED+cache_hits>0 (network_verified=false); ASSOCIATION_UNVERIFIED/INCOMPLETE/FAIL -> BUILD_EVIDENCE_GATE_FAILED",
    "tests": "gate_logic_tests: Windows Python -I; blocks extracted verbatim from g3_build_v14.sh; no WSL/Docker/build"
  },
  "environment_eventE_ruling": {
    "gpt139": "NO new isolation recovery authorization and NO new keepalive this round; event E root cause remains UNKNOWN; first do read-only source investigation (Ubuntu-24.04 start source / autostart mechanisms / other programs triggering WSL; do not attribute from vhdx mtime alone); do not run recovery, do not start a new keepalive, do not re-run precheck to bypass BLOCKED_ENV, do not start S06; if recovery later confirmed necessary, submit a separate authorization bound to script SHA 63eac81f...; new keepalive likewise separately after environment is stable (duration/unique instance/identity record/remaining threshold)",
    "record_file": EVT_E + "/isolation-drift-event-E.json"
  },
  "gate_logic_tests": {
    "script": "_gateB-helper/test_v14_gate_logic.py",
    "script_sha256": sha(EV / "_gateB-helper/test_v14_gate_logic.py"),
    "output": "_gateB-helper/v14_gate_logic_tests.out.txt",
    "output_sha256": sha(EV / "_gateB-helper/v14_gate_logic_tests.out.txt"),
    "tests_pass": 19, "tests_fail": 0,
    "build_script_sha256_at_test": (re.search(r"script_sha256=([0-9a-f]{64})", rd(EV / "_gateB-helper/v14_gate_logic_tests.out.txt")).group(1) if "script_sha256=" in rd(EV / "_gateB-helper/v14_gate_logic_tests.out.txt") else None),
    "note": "Windows Python -I; three embedded python blocks extracted verbatim from g3_build_v14.sh; fixtures synthetic (P2-like proxy records; real dry-run docker outputs); no WSL/Docker/build/state change"
  }
}
raw = BIND.read_text(encoding="utf-8") if BIND.exists() else ""
indent = 1 if raw.startswith('{\n "') else 2
BIND.write_bytes((json.dumps(bind, ensure_ascii=False, indent=indent) + "\n").encode("utf-8"))
new_bind = sha(BIND)
print("binding", new_bind, "indent", indent)

# 4. authorization draft rows
a = AUTH.read_text(encoding="utf-8")
rows = {
    "v1.4 任务书 SHA-256": new_tb,
    "`g3_driver_v14.py` SHA-256": bind["scripts"]["g3_driver_v14.py"]["sha256"],
    "`g3_build_v14.sh` SHA-256": bind["scripts"]["g3_build_v14.sh"]["sha256"],
    "`g3_s06_precheck_v14.sh` SHA-256": bind["scripts"]["g3_s06_precheck_v14.sh"]["sha256"],
    "`v14-script-sha256.txt` SHA-256": bind["script_manifest"]["sha256"],
    "`v14-version-binding.json` SHA-256": new_bind,
}
a2 = a
for label, val in rows.items():
    pat = re.compile(r"(\| " + re.escape(label) + r" \| `)[0-9a-f]{64}(`)")
    n = len(pat.findall(a2))
    assert n == 1, (label, n)
    a2 = pat.sub(lambda m: m.group(1) + val + m.group(2), a2)
if a2 != a:
    AUTH.write_bytes(a2.encode("utf-8"))
print("auth", sha(AUTH), "changed", a2 != a)
print("TASKBOOK", new_tb, TB.stat().st_size)
for f in SCRIPTS: print(f, bind["scripts"][f]["sha256"])
print("SUMMARY", json.dumps({"taskbook": new_tb, "manifest": sha(SHA_SET), "binding": new_bind, "auth": sha(AUTH)}, ensure_ascii=False))
