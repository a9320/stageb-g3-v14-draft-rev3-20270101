#!/bin/bash
# G3 S06 v1.4 precheck (GPT建议137: S06 uses the LEGACY builder `DOCKER_BUILDKIT=0 docker build --network=host`):
# READ-ONLY, fail-closed. Never starts/stops/restarts/modifies Docker, proxy, network rules, budget monitor,
# watchdog, S1 or S2. Any unverifiable / mismatched item -> non-zero exit; the ONLY PASS exit is the final line.
# 核验 5 (v1.4): 5a legacy builder help/--network/--build-arg availability; 5b classic-builder read-only availability
# (Dockerfile.effective exists and has no BuildKit-only syntax; pinned base image present locally with RepoDigest).
# No buildx/BuildKit entitlement check is part of the v1.4 verdict (legacy builder has no entitlement concept).
set -u
EV="/mnt/d/desk-top/NVIDIA DGX Spark黑客松/ic27-tmp/g3-r3-20270101"
OUT="/tmp/v14-precheck-dryrun-20270101T222827/out"; mkdir -p "$OUT"
FAILS=()
PASS_N=0
LOG="$OUT/precheck-v14.txt"
ok(){ PASS_N=$((PASS_N+1)); echo "PASS  $1" | tee -a "$LOG"; }
bad(){ FAILS+=("$1"); echo "FAIL  $1" | tee -a "$LOG"; }
echo "== G3 S06 v1.4 precheck (read-only; legacy builder per GPT建议137) ==" > "$LOG"
date -Iseconds >> "$LOG"

# ---------- 核验 0: script version + SHA binding (v1.4) ----------
{
  echo "== 核验0 script SHA binding (v1.4) =="; date -Iseconds
  if [ -f "$EV/00-precheck/v14-script-sha256.txt" ]; then
    echo "-- bound manifest --"; cat "$EV/00-precheck/v14-script-sha256.txt"
    echo "-- sha256sum -c (from \$EV) --"
    (cd "$EV" && sha256sum -c 00-precheck/v14-script-sha256.txt) 2>&1; echo "sha_c_rc=$?"
  else
    echo "BOUND_MANIFEST_MISSING"
  fi
  echo "-- actual new (v1.4) --"; sha256sum "$EV/scripts/g3_driver_v14.py" "$EV/scripts/g3_build_v14.sh" "$EV/scripts/g3_s06_precheck_v14.sh" 2>&1
  echo "-- v1.3 FINAL (frozen; must be unchanged) --"; sha256sum "$EV/scripts/g3_driver_v13.py" "$EV/scripts/g3_build_v13.sh" "$EV/scripts/g3_s06_precheck_v13.sh" 2>&1
  echo "-- original (must be unchanged) --"; sha256sum "$EV/scripts/g3_driver.py" "$EV/scripts/g3_build.sh" 2>&1
} > "$OUT/script-sha256-check.txt" 2>&1
SHA_C_RC=$(sed -n 's/^sha_c_rc=//p' "$OUT/script-sha256-check.txt" | tail -1)
ORIG_DRIVER=$(sha256sum "$EV/scripts/g3_driver.py" | awk '{print $1}')
ORIG_BUILD=$(sha256sum "$EV/scripts/g3_build.sh" | awk '{print $1}')
V13_DRIVER=$(sha256sum "$EV/scripts/g3_driver_v13.py" | awk '{print $1}')
V13_BUILD=$(sha256sum "$EV/scripts/g3_build_v13.sh" | awk '{print $1}')
V13_PRE=$(sha256sum "$EV/scripts/g3_s06_precheck_v13.sh" | awk '{print $1}')
if [ -f "$EV/00-precheck/v14-script-sha256.txt" ] && [ "${SHA_C_RC:-1}" = "0" ]; then ok "核验0 新脚本 SHA 与 v14-script-sha256.txt 一致"; else bad "核验0 v14-script-sha256.txt 缺失或 sha256sum -c 失败"; fi
if [ "$ORIG_DRIVER" = "6fb08a1d7314df203ccfa569faa710b83a569b77f8073291ad7214c72ff0e2c2" ] && [ "$ORIG_BUILD" = "d8307cd9331ecdee646d1f4b9ff7547c57480ea6e068613f7059bd6575fa3719" ]; then ok "核验0 原脚本 SHA 不变（driver 6fb08a1d… / build d8307cd9…）"; else bad "核验0 原脚本 SHA 已变化"; fi
if [ "$V13_DRIVER" = "9255b9f1dd768e04e8d22dd5f2d00e9e39a40abcf5b02a296ef9f156c8e60f15" ] && [ "$V13_BUILD" = "47c1d965c23e7d7558495467898124340acfbbfd284af40e638c338bf6c64257" ] && [ "$V13_PRE" = "7ce82e2f7aa918cd23504e3eb0b912b7084c7e84daba5553cc3eac7f50891d87" ]; then ok "核验0 v1.3 FINAL 冻结脚本 SHA 不变（driver 9255b9f1… / build 47c1d965… / precheck 7ce82e2f…）"; else bad "核验0 v1.3 FINAL 冻结脚本 SHA 已变化"; fi

# ---------- 核验 1: Windows budget monitor (state fields + Windows identity file schema) ----------
BSTATE="$EV/08-budget/budget_state.json"
WINID="$EV/08-budget/budget-monitor-process-check.json"
python3 - "$BSTATE" "$WINID" "$OUT/budget-monitor-check.json" <<'PY'
import json, sys, time, os, datetime
p, winp, outp = sys.argv[1], sys.argv[2], sys.argv[3]
EXP_PID, EXP_FT = 23164, 134432544319860552
EXP_EXE = r"D:\python\python3.12.10\python.exe"
EXP_NAME = "python.exe"
EXP_LOG = r"ic27-tmp\g3-r3-20270101\08-budget\budget_samples.jsonl"
EXP_STATE = r"ic27-tmp\g3-r3-20270101\08-budget\budget_state.json"
c = {}; res = {"checks": c}
try:
    st = json.load(open(p, encoding="utf-8"))
    ts = datetime.datetime.fromisoformat(st["ts"])
    now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8)))
    age = (now - ts).total_seconds()
    mt = time.time() - os.path.getmtime(p)
    res["state"] = st; res["state_age_s"] = round(age, 3); res["state_mtime_age_s"] = round(mt, 3)
    c["state_pid_is_23164"] = st.get("pid") == EXP_PID
    c["state_filetime"] = st.get("proc_start_utc_filetime") == EXP_FT
    c["state_status_ok"] = st.get("status") == "OK"
    c["state_ts_fresh_0_to_10"] = (0.0 <= age <= 10.0) and ts.tzinfo is not None
    c["state_mtime_fresh_0_to_10"] = (0.0 <= mt <= 10.0)
    # Windows identity file: full schema + content check (P1-1)
    if os.path.exists(winp):
        mt_w = time.time() - os.path.getmtime(winp)
        res["windows_identity_file_mtime_age_s"] = round(mt_w, 3)
        c["windows_identity_file_fresh_le_300s"] = (0.0 <= mt_w <= 300.0)
        try:
            w = json.load(open(winp, encoding="utf-8"))
            res["windows_identity"] = w
            pr = w.get("process", {})
            cmd = pr.get("CommandLine") or ""
            c["win_pid_23164"] = pr.get("PID") == EXP_PID
            c["win_filetime"] = pr.get("proc_start_utc_filetime") == EXP_FT
            c["win_executable_path"] = (pr.get("ExecutablePath") or "").lower() == EXP_EXE.lower()
            c["win_name"] = (pr.get("Name") or pr.get("ProcessName")) == EXP_NAME
            c["win_cmdline_has_log"] = EXP_LOG in cmd
            c["win_cmdline_has_state"] = EXP_STATE in cmd
            c["win_cmdline_has_monitor_script"] = "g1e_budget_monitor.py" in cmd
            c["win_ok_true"] = w.get("ok") is True
            c["win_matches_gate0_record"] = w.get("matches_gate0_record") is True
        except Exception as e:
            res["windows_identity_error"] = repr(e); c["win_ok_true"] = False; c["win_matches_gate0_record"] = False
    else:
        c["windows_identity_file_fresh_le_300s"] = False; c["win_ok_true"] = False; c["win_matches_gate0_record"] = False
    res["ok"] = all(c.values())
except Exception as e:
    res["error"] = repr(e); res["ok"] = False
json.dump(res, open(outp, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print(json.dumps({"ok": res["ok"], "checks": c, "age": res.get("state_age_s")}, ensure_ascii=False))
PY
BM=$(python3 -c "import json;print(json.load(open('$OUT/budget-monitor-check.json'))['ok'])")
if [ "$BM" = "True" ]; then ok "核验1 预算监控 state（pid/FILETIME/status/0≤age≤10/0≤mtime≤10）+ Windows 身份文件 schema 与 Gate 0 记录一致"; else bad "核验1 预算监控身份或新鲜度无法确认（见 budget-monitor-check.json）"; fi

# ---------- 核验 2: Docker Engine ----------
{
  echo "== 核验2 Docker Engine =="; date -Iseconds
  echo "-- is-active x3 --"; systemctl is-active docker.service docker.socket containerd.service
  echo "-- docker version --"; docker version 2>&1
  echo "-- docker info (summary) --"; docker info --format 'ServerVersion={{.ServerVersion}} Arch={{.Architecture}} Cgroup={{.CgroupVersion}} Driver={{.Driver}}' 2>&1
  echo "-- docker socket --"; ls -la /var/run/docker.sock 2>&1
  echo "-- tcp 2375/2376 --"; ss -lntp 2>/dev/null | grep -E ':2375|:2376' || echo none
  echo "-- npipe --"; echo "npipe_not_applicable_on_linux=recorded"
} > "$OUT/engine-check.txt" 2>&1
ACT3=$(grep -c '^active$' "$OUT/engine-check.txt")
SV=$(grep -o 'ServerVersion=[0-9.]*' "$OUT/engine-check.txt" | head -1)
if [ "$ACT3" = "3" ] && [ "$SV" = "ServerVersion=29.10.2" ] && ! grep -q ':2375\|:2376' "$OUT/engine-check.txt"; then ok "核验2 Docker Engine active×3 / ServerVersion 29.10.2 / 无 TCP"; else bad "核验2 Docker Engine 状态/版本/边界异常 (active=$ACT3 $SV)"; fi

# ---------- 核验 3: BUILD proxy identity + EXACT 127.0.0.1:18080 listen (P0-3) ----------
PROXY_PID=1442; PROXY_ST=24127
{
  echo "== 核验3 BUILD proxy =="; date -Iseconds
  echo "-- expected --"; echo "pid=$PROXY_PID starttime=$PROXY_ST bind=127.0.0.1 port=18080"
  echo "-- /proc stat starttime --"; awk '{print "starttime="$22}' "/proc/$PROXY_PID/stat" 2>&1
  echo "-- cmdline --"; tr '\0' ' ' < "/proc/$PROXY_PID/cmdline" 2>&1; echo
  echo "-- ss -lntp 18080 (raw) --"; ss -lntp 2>/dev/null | grep 18080 || echo NO_LISTEN
  echo "-- proxy.log proxy_start --"; head -1 "$EV/01-network/allowlist-build/proxy.log" 2>&1
} > "$OUT/proxy-check.txt" 2>&1
PST=$(awk '{print $22}' "/proc/$PROXY_PID/stat" 2>/dev/null)
PCMD=$(tr '\0' ' ' < "/proc/$PROXY_PID/cmdline" 2>/dev/null)
# exact bind assertion: local address column must be exactly 127.0.0.1:18080 and the owning pid must be PROXY_PID
PLISTEN=$(ss -lntp 2>/dev/null | awk -v pid="$PROXY_PID" 'NR>1 && $4=="127.0.0.1:18080" && index($0, "pid=" pid ",") {n++} END{print n+0}')
# POTHER: ANY listener on :18080 that is not exactly (127.0.0.1:18080 AND pid=PROXY_PID) -> must be 0 (0.0.0.0/::/other pid all fail)
POTHER=$(ss -lntp 2>/dev/null | awk -v pid="$PROXY_PID" 'NR>1 && index($0, ":18080") && !($4=="127.0.0.1:18080" && index($0, "pid=" pid ",")) {n++} END{print n+0}')
PSTART=$(head -1 "$EV/01-network/allowlist-build/proxy.log" 2>/dev/null)
PSHA=$(sha256sum /root/g3/g3_allowlist_proxy.py 2>/dev/null | awk '{print $1}')
echo "-- proxy script sha256 -- $PSHA (expected de4e6357b9156508c425c01f9cb585f5975de6fd69fea5787690ab462b5481ae)" >> "$OUT/proxy-check.txt"
# Structured verdict (JSON parse of proxy_start; fixed-string comparisons) -- avoids regex/grep range pitfalls found in the 2027-01-01 sandbox dry-run.
PX=$(PSTART="$PSTART" PCMD="$PCMD" PST="$PST" PROXY_ST="$PROXY_ST" PLISTEN="$PLISTEN" POTHER="$POTHER" PSHA="$PSHA" python3 - <<'PY'
import json, os
e = os.environ; r = []
if e.get("PST") != e.get("PROXY_ST"): r.append("starttime=%s exp=%s" % (e.get("PST"), e.get("PROXY_ST")))
if e.get("PLISTEN") != "1": r.append("exact_listen=%s" % e.get("PLISTEN"))
if e.get("POTHER") != "0": r.append("other_bind=%s" % e.get("POTHER"))
cmd = e.get("PCMD", "")
for needle in ("/root/g3/g3_allowlist_proxy.py --port 18080", "allowlist-build/proxy.log"):
    if needle not in cmd: r.append("cmdline lacks %s" % needle)
if e.get("PSHA") != "de4e6357b9156508c425c01f9cb585f5975de6fd69fea5787690ab462b5481ae": r.append("proxy sha=%s" % e.get("PSHA"))
ALLOW8 = {"httpbin.org","download.docker.com","archive.ubuntu.com","security.ubuntu.com","dl-cdn.alpinelinux.org","cdn.alpinelinux.org","pypi.org","files.pythonhosted.org"}
try:
    j = json.loads(e.get("PSTART", ""))
    if set(j.get("allow") or []) != ALLOW8 or len(j.get("allow") or []) != 8: r.append("proxy_start allow != 8 hosts")
    if j.get("event") != "proxy_start" or j.get("port") != 18080: r.append("proxy_start event/port")
    if float(j.get("idle_timeout", -1)) != 600.0: r.append("idle_timeout=%r" % (j.get("idle_timeout"),))
except Exception as ex:
    r.append("proxy_start line unparseable: %r" % (ex,))
print("PASS" if not r else "FAIL(" + "; ".join(r) + ")")
PY
)
if [ "$PX" = "PASS" ]; then ok "核验3 BUILD 代理 pid 1442 / starttime 24127 / 脚本 SHA de4e6357… / 精确绑定 127.0.0.1:18080 且无其他 18080 监听 / proxy_start allow 恰 8 主机 / idle 600.0"; else bad "核验3 BUILD 代理身份或监听不符 ($PX)"; fi

# ---------- 核验 4: G1 isolation (read-only; do NOT re-apply) ----------
{
  echo "== 核验4 isolation (read-only) =="; date -Iseconds
  echo "-- ip rule show --"; ip rule show
  echo "-- ip route show --"; ip route show
  echo "-- ip route show table 100 --"; ip route show table 100
  echo "-- ip -6 route show --"; ip -6 route show
  echo "-- rp_filter all/eth0 --"; cat /proc/sys/net/ipv4/conf/all/rp_filter; cat /proc/sys/net/ipv4/conf/eth0/rp_filter
  echo "-- isolation script sha256 (expected 63eac81fe33e59e48a44d4b6318081b828aecccf04263e533b94f7bd99e9dcaa) --"; sha256sum /root/g2/g1c_apply_isolation.sh 2>&1
  echo "-- ip -br link (shared WSL netns; informational) --"; ip -br link 2>&1
} > "$OUT/isolation-check.txt" 2>&1
ISO=1; ISOR=""
grep -q "^63eac81fe33e59e48a44d4b6318081b828aecccf04263e533b94f7bd99e9dcaa  /root/g2/g1c_apply_isolation.sh$" "$OUT/isolation-check.txt" || { ISO=0; ISOR="$ISOR isolation-script-sha;"; }
grep -q "100:.*from all fwmark 0x1 lookup 100" "$OUT/isolation-check.txt" || { ISO=0; ISOR="$ISOR rule100;"; }
awk '/-- ip route show --/{f=1;next}/-- ip route show table 100 --/{f=0}f' "$OUT/isolation-check.txt" | grep -q "^default" && { ISO=0; ISOR="$ISOR main-has-default-route;"; }
awk '/-- ip route show table 100 --/{f=1;next}/-- ip -6 route show --/{f=0}f' "$OUT/isolation-check.txt" | grep -q "default via 172.18.16.1" || { ISO=0; ISOR="$ISOR table100-default;"; }
awk '/-- ip -6 route show --/{f=1;next}/-- rp_filter/{f=0}f' "$OUT/isolation-check.txt" | grep -qv '^fe80::/64' && { ISO=0; ISOR="$ISOR ipv6-non-link-local;"; }
RPF=$(sed -n '/-- rp_filter/{n;p;n;p}' "$OUT/isolation-check.txt" | tr -d ' \n')
[ "$RPF" = "00" ] || { ISO=0; ISOR="$ISOR rp_filter_all_eth0=${RPF:-unreadable}(exp 00);"; }
if [ "$ISO" = "1" ]; then ok "核验4 G1 隔离六项一致（只读：脚本 SHA / rule 100 / main 无默认 / table 100 / IPv6 link-local / rp_filter 00）"; else bad "核验4 G1 隔离缺失或不一致（只读，不重新应用）:$ISOR"; fi

# ---------- 核验 5: LEGACY builder availability (read-only; GPT建议137) ----------
{
  echo "== 核验5 legacy builder (DOCKER_BUILDKIT=0 docker build) availability =="; date -Iseconds
  echo "-- docker client/server version --"; docker version --format 'client={{.Client.Version}} server={{.Server.Version}}' 2>&1
  echo "-- informational only (NOT used by S06 v1.4): docker buildx version --"; docker buildx version 2>&1 || true
  echo "-- DOCKER_BUILDKIT=0 docker build --help (legacy builder) --"
  DOCKER_BUILDKIT=0 docker build --help 2>&1; echo "legacy_help_rc=$?"
  echo "-- Dockerfile.effective present? --"; ls -la "$EV/04-compose/Dockerfile.effective" 2>&1
  echo "-- build-context present (GPT138 P1-3)? --"; if [ -d /root/g3-r3/build-context ]; then echo "build_context_present=true"; else echo "build_context_present=false"; fi; ls -ld /root/g3-r3/build-context 2>&1
  echo "-- BuildKit-only syntax scan in Dockerfile.effective (all counts must be 0) --"
  if [ -f "$EV/04-compose/Dockerfile.effective" ]; then
    echo "mount_flag_hits=$(grep -c -- '--mount=' "$EV/04-compose/Dockerfile.effective" || true)"
    echo "secret_flag_hits=$(grep -c -- '--secret=' "$EV/04-compose/Dockerfile.effective" || true)"
    echo "ssh_flag_hits=$(grep -c -- '--ssh=' "$EV/04-compose/Dockerfile.effective" || true)"
    echo "run_network_hits=$(grep -cE '^[[:space:]]*RUN[[:space:]].*--network=' "$EV/04-compose/Dockerfile.effective" || true)"
    echo "heredoc_hits=$(grep -c '<<' "$EV/04-compose/Dockerfile.effective" || true)"
    echo "syntax_directive_hits=$(grep -c '^# syntax=' "$EV/04-compose/Dockerfile.effective" || true)"
    echo "-- Dockerfile.effective (read-only) --"; cat "$EV/04-compose/Dockerfile.effective"
  else
    echo "DOCKERFILE_EFFECTIVE_MISSING"
  fi
  echo "-- pinned base image local presence --"
  docker image inspect --format 'id={{.Id}} arch={{.Architecture}} os={{.Os}} repodigests={{json .RepoDigests}}' 'python:3.11-alpine@sha256:7daf79ce858583aa9d034191ef659bb8389b0a6e0782515dd4e91604360de332' 2>&1; echo "base_inspect_rc=$?"
} > "$OUT/builder-check.txt" 2>&1
LB=1
grep -q 'legacy_help_rc=0' "$OUT/builder-check.txt" || LB=0
grep -q '^Usage:  docker build \[OPTIONS\]' "$OUT/builder-check.txt" || LB=0
grep -q -- '--network string' "$OUT/builder-check.txt" || LB=0
grep -q 'Set the networking mode for the RUN' "$OUT/builder-check.txt" || LB=0
grep -q 'instructions during build' "$OUT/builder-check.txt" || LB=0
grep -q -- '--build-arg' "$OUT/builder-check.txt" || LB=0
grep -q 'server=29.10.2' "$OUT/builder-check.txt" || LB=0
if [ "$LB" = "1" ]; then ok "核验5a 经典构建器可用（DOCKER_BUILDKIT=0 docker build --help rc=0；Usage: docker build [OPTIONS]；--network string = Set the networking mode for the RUN instructions during build（帮助输出换行显示）；--build-arg；server 29.10.2；不使用 buildx/BuildKit、不涉及 entitlement）"; else bad "核验5a 经典构建器可用性无法确认（DOCKER_BUILDKIT=0 docker build --help / Usage / --network string / 说明文本 / --build-arg / server 29.10.2）"; fi
LB2=1
grep -q '^DOCKERFILE_EFFECTIVE_MISSING' "$OUT/builder-check.txt" && LB2=0
grep -q '^build_context_present=true$' "$OUT/builder-check.txt" || LB2=0
for k in mount_flag_hits secret_flag_hits ssh_flag_hits run_network_hits heredoc_hits syntax_directive_hits; do
  grep -q "^${k}=0$" "$OUT/builder-check.txt" || LB2=0
done
grep -q '^base_inspect_rc=0$' "$OUT/builder-check.txt" || LB2=0
grep -q 'python@sha256:7daf79ce858583aa9d034191ef659bb8389b0a6e0782515dd4e91604360de332' "$OUT/builder-check.txt" || LB2=0
if [ "$LB2" = "1" ]; then ok "核验5b 经典构建器只读可用性：Dockerfile.effective 存在且无 BuildKit-only 语法（--mount/--secret/--ssh/RUN --network/heredoc/# syntax 均 0 命中）；build-context 存在（/root/g3-r3/build-context）；pinned base 镜像本地存在且 RepoDigests 含 python@sha256:7daf79…e332（无拉取）"; else bad "核验5b 经典构建器只读可用性不满足（Dockerfile.effective 缺失或含 BuildKit-only 语法 / build-context 缺失 / pinned base 镜像本地不存在或 RepoDigest 不符）→ BLOCKED_ENV"; fi

# ---------- 核验 6: daemon resources (identity-based reconciliation, P1-4) ----------
timeout 15s docker ps -a --no-trunc > "$OUT/daemon-ps.txt" 2>&1
timeout 15s docker images -a --digests --no-trunc > "$OUT/daemon-images.txt" 2>&1
timeout 15s docker network ls --no-trunc > "$OUT/daemon-networks.txt" 2>&1
timeout 15s docker volume ls > "$OUT/daemon-volumes.txt" 2>&1
timeout 15s docker system df -v > "$OUT/daemon-df.txt" 2>&1
{
  echo "== 核验6 daemon resources (read-only; identity-based) =="; date -Iseconds
  echo "-- images --"; cat "$OUT/daemon-images.txt"
  echo "-- RepoDigests of pinned image --"; docker image inspect --format '{{json .RepoDigests}}' 'python:3.11-alpine@sha256:7daf79ce858583aa9d034191ef659bb8389b0a6e0782515dd4e91604360de332' 2>&1
  echo "-- networks --"; cat "$OUT/daemon-networks.txt"
  echo "-- volumes --"; cat "$OUT/daemon-volumes.txt"
  echo "-- ps -a --"; cat "$OUT/daemon-ps.txt"
  echo "-- target tag --"; docker image inspect bench-pilot-flagcmd/web_flag:g3 >/dev/null 2>&1 && echo TAG_PRESENT || echo TAG_ABSENT
  echo "-- S04-early baseline images file --"; cat "$EV/03-image/engine-start/docker-image-baseline.txt" 2>&1
  echo "-- S04-early baseline networks (from docker-resource-baseline.txt) --"; sed -n '/-- networks --/,/-- volumes --/p' "$EV/03-image/engine-start/docker-resource-baseline.txt" 2>&1
  echo "-- build cache: S04 baseline vs now --"; grep -A1 'Build cache usage' "$EV/03-image/engine-start/docker-resource-baseline.txt" 2>&1 | head -2; grep -A1 'Build cache usage' "$OUT/daemon-df.txt" | head -2
} > "$OUT/daemon-state-check.txt" 2>&1
python3 - "$OUT" "$EV/03-image/engine-start/docker-resource-baseline.txt" "$EV/03-image/engine-start/docker-image-baseline.json" "$OUT/daemon-reconcile.json" <<'PY'
import json, sys, re
outp_dir, base_res, base_img, outp = sys.argv[1:5]
c = {}
def rd(p):
    try: return open(p, encoding="utf-8", errors="replace").read()
    except Exception: return ""
imgs = rd(outp_dir + "/daemon-images.txt"); nets = rd(outp_dir + "/daemon-networks.txt")
vols = rd(outp_dir + "/daemon-volumes.txt"); ps = rd(outp_dir + "/daemon-ps.txt"); df = rd(outp_dir + "/daemon-df.txt")
base = rd(base_res); bj = json.load(open(base_img, encoding="utf-8"))
def network_ids(txt):
    # identity comparison: 12-char network ID (S04 baseline recorded 12-char IDs; --no-trunc gives 64) + name + driver + scope
    return sorted((m[0][:12], m[1], m[2], m[3]) for m in re.findall(r"^([0-9a-f]{12,64})\s+(\S+)\s+(\S+)\s+(\S+)\s*$", txt, re.M))
cur_nets = network_ids(nets)
base_nets = network_ids(base[base.index("-- networks --"):base.index("-- volumes --")]) if "-- networks --" in base else []
c["networks_identical_id_name_driver_scope"] = cur_nets == base_nets and len(cur_nets) == 3
base_ids = sorted(x["image_id"] for x in bj.get("images", []))
cur_rows = [l.split() for l in imgs.splitlines()[1:] if l.strip()]
cur_ids = sorted(set(r[3].replace("sha256:", "") for r in cur_rows if len(r) >= 4))
c["image_ids_equal_baseline"] = cur_ids == base_ids and len(cur_ids) == 1
c["pinned_repo_digest_present"] = "python@sha256:7daf79ce858583aa9d034191ef659bb8389b0a6e0782515dd4e91604360de332" in rd(outp_dir + "/daemon-state-check.txt")  # RepoDigests line (docker images prints only sha256:)
c["no_containers"] = len([l for l in ps.splitlines()[1:] if l.strip()]) == 0
c["no_volumes"] = len([l for l in vols.splitlines()[1:] if l.strip()]) == 0
c["target_tag_absent"] = "TAG_ABSENT" in rd(outp_dir + "/daemon-state-check.txt")
def cache_bytes(txt):
    m = re.search(r"Build cache usage:\s*([0-9.]+)\s*([kMGT]?B)", txt)
    if not m: return None
    v = float(m.group(1)); u = m.group(2)
    mult = {"B":1,"kB":1e3,"MB":1e6,"GB":1e9}.get(u,1)
    return int(v*mult)
bc0 = cache_bytes(base); bc1 = cache_bytes(df)
c["build_cache_recorded"] = bc0 is not None and bc1 is not None
c["build_cache_unchanged_or_explained"] = (bc0 == bc1) if (bc0 is not None and bc1 is not None) else False
res = {"checks": c, "baseline_networks": base_nets, "current_networks": cur_nets, "baseline_image_ids": base_ids, "current_image_ids": cur_ids,
       "build_cache_bytes_baseline": bc0, "build_cache_bytes_now": bc1, "ok": all(c.values())}
json.dump(res, open(outp, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print(json.dumps({"ok": res["ok"], "checks": c, "cache": [bc0, bc1]}, ensure_ascii=False))
PY
DS=$(python3 -c "import json;print(json.load(open('$OUT/daemon-reconcile.json'))['ok'])")
if [ "$DS" = "True" ]; then ok "核验6 daemon 资源身份对账：网络 ID/名/驱动/作用域==S04 基线；镜像 ID==基线且 RepoDigest 含 pinned；无容器/卷；目标 tag 不存在；build cache 基线==当前"; else bad "核验6 daemon 资源身份对账失败（见 daemon-reconcile.json）"; fi

# ---------- keepalive v1.3: identity-based (P1-3 + GPT建议130 ②: ONE approved 21600 s keepalive, unique argv0) ----------
# Recorded 2027-01-01 18:10:33 CST by _gateB-helper/wsl_keepalive_v13_start.sh (00-precheck/gateB-pre-s00/keepalive-v13-20270101T181033/):
KA_PID=4476; KA_TAG="g3-r3-keepalive-v13-20270101"; KA_DUR=21600; KA_ST_EXP=1121920; KA_PPID_EXP=4454
KA_OLD_PID=474   # historical keepalive (sleep 14400, 15:03:38 -> 19:03:38): recorded only, never used for the verdict, never touched
{
  echo "== keepalive v1.3 (identity-based; GPT建议130 ② approved once) =="; date -Iseconds
  echo "-- expected: pid=$KA_PID cmdline='$KA_TAG $KA_DUR' starttime_ticks=$KA_ST_EXP ppid=$KA_PPID_EXP (/init of launching wsl.exe session; 1 after reparent) start 2027-01-01T18:10:33+08:00 expires 2027-01-02T00:10:33+08:00 --"
  echo "-- /proc/$KA_PID/stat (state ppid starttime) --"; awk '{print "state="$3" ppid="$4" starttime="$22}' "/proc/$KA_PID/stat" 2>&1
  echo "-- /proc/$KA_PID/cmdline --"; tr '\0' ' ' < "/proc/$KA_PID/cmdline" 2>&1; echo
  echo "-- /proc/$KA_PID/status (Name/PPid/State) --"; grep -E '^(Name|PPid|State):' "/proc/$KA_PID/status" 2>&1
  echo "-- parent cmdline --"; PP=$(awk '{print $4}' "/proc/$KA_PID/stat" 2>/dev/null); [ -n "$PP" ] && tr '\0' ' ' < "/proc/$PP/cmdline" 2>&1; echo
  echo "-- processes with the tag (must be exactly 1) --"; ps -eo pid,ppid,lstart,etimes,args | grep -F "$KA_TAG" | grep -v grep || echo none
  echo "-- historical keepalive $KA_OLD_PID (informational) --"; ps -o pid,ppid,lstart,etimes,args -p "$KA_OLD_PID" 2>&1 | tail -1
} > "$OUT/keepalive-check.txt" 2>&1
KA=0; KREASON="missing"
KA_CNT=$(ps -eo args | grep -c "^$KA_TAG " || true)
if [ -d "/proc/$KA_PID" ]; then
  KA_STATE=$(awk '{print $3}' "/proc/$KA_PID/stat"); KA_PPID=$(awk '{print $4}' "/proc/$KA_PID/stat")
  KA_CMD=$(tr '\0' ' ' < "/proc/$KA_PID/cmdline" | sed 's/ *$//')
  KA_START=$(awk '{print $22}' "/proc/$KA_PID/stat"); HZ=$(getconf CLK_TCK); UPT=$(awk '{print int($1)}' /proc/uptime)
  KELAPSED=$((UPT - KA_START / HZ)); KREMAIN=$((KA_DUR - KELAPSED))
  KA_WALL=$(date -d "@$(( $(date +%s) - KELAPSED ))" +%Y-%m-%dT%H:%M:%S)
  KA_ST_OK=0; [ "$KA_START" = "$KA_ST_EXP" ] && KA_ST_OK=1
  KA_PPID_OK=0; { [ "$KA_PPID" = "$KA_PPID_EXP" ] || [ "$KA_PPID" = "1" ]; } && KA_PPID_OK=1
  KA_CMD_OK=0; [ "$KA_CMD" = "$KA_TAG $KA_DUR" ] && KA_CMD_OK=1
  KA_ONE=0; [ "$KA_CNT" = "1" ] && KA_ONE=1
  echo "keepalive_pid=$KA_PID state=$KA_STATE ppid=$KA_PPID ppid_ok=$KA_PPID_OK cmd='$KA_CMD' cmd_ok=$KA_CMD_OK starttime_ticks=$KA_START expected=$KA_ST_EXP starttime_ok=$KA_ST_OK tagged_count=$KA_CNT single_instance=$KA_ONE start_wall=$KA_WALL elapsed_s=$KELAPSED remain_s=$KREMAIN need_s=10920" >> "$OUT/keepalive-check.txt"
  # identity: exact pid, alive (not Z), cmdline exactly '<tag> 21600', starttime ticks == record, PPID == record (or reparented 1),
  # exactly one tagged process, remaining >= 10920 s. Any mismatch -> BLOCKED_ENV (no renew / no restart / no second instance).
  if [ "$KA_STATE" != "Z" ] && [ "$KA_CMD_OK" = "1" ] && [ "$KA_ST_OK" = "1" ] && [ "$KA_PPID_OK" = "1" ] && [ "$KA_ONE" = "1" ] && [ "$KREMAIN" -ge 10920 ]; then KA=1; else KREASON="state=$KA_STATE cmd='$KA_CMD'(ok=$KA_CMD_OK) st=$KA_START(exp $KA_ST_EXP) ppid=$KA_PPID count=$KA_CNT remain=$KREMAIN"; fi
fi
[ "$KA" = "1" ] && echo "KA_IDENTITY=PASS" >> "$OUT/keepalive-check.txt" || echo "KA_IDENTITY=FAIL ($KREASON)" >> "$OUT/keepalive-check.txt"
if [ "$KA" = "1" ]; then ok "keepalive v1.3 PID 4476 身份联合核验（cmdline=='$KA_TAG 21600'/state≠Z/starttime ticks==1121920/PPID==4454 或重挂 1/唯一实例）且剩余 ≥ 10920 s"; else bad "keepalive v1.3 PID 4476 身份不符、非唯一实例或剩余不足 10920 s（$KREASON）→ BLOCKED_ENV（不得自行续期/重启/另起第二个）"; fi

# ---------- 核验 4b: WSL distro constraint (GPT建议130 ③ / §3.9: Ubuntu-24.04 + docker-desktop must be Stopped) ----------
WSLEXE=/mnt/c/Windows/System32/wsl.exe
WSLL=$("$WSLEXE" -l -v 2>/dev/null | tr -d "\0" || true)
if [ -n "$WSLL" ]; then
  echo "$WSLL" > "$OUT/wsl-distro-states.txt"
  DS_N=$(echo "$WSLL" | grep -E '^\s*\*?\s*(Ubuntu-24\.04|docker-desktop)\s' | grep -c -E '\sStopped\s' || true)
  DS_T=$(echo "$WSLL" | grep -c -E '^\s*\*?\s*(Ubuntu-24\.04|docker-desktop)\s' || true)
  BP_R=$(echo "$WSLL" | grep -E '^\s*\*?\s*bench-pilot-disposable\s' | grep -c -E '\sRunning\s' || true)
  if [ "$DS_N" = "2" ] && [ "$DS_T" = "2" ] && [ "$BP_R" = "1" ]; then ok "核验4b WSL 发行版约束（启动前快照，非 S06 全程监控）：Ubuntu-24.04 / docker-desktop 均 Stopped，bench-pilot-disposable Running（降低并发干扰风险的必要条件；发行版停止不代表共享网络参数已恢复，核验 4 实时隔离参数才是准入依据；S06 期间如其他发行版启动必须停止并重新核验）"; else bad "核验4b WSL 发行版约束不满足（Ubuntu-24.04/docker-desktop 非均 Stopped 或 bench-pilot 非 Running；stopped=$DS_N/$DS_T bench_running=$BP_R）→ BLOCKED_ENV"; fi
else
  echo "WSL_LIST_UNAVAILABLE" > "$OUT/wsl-distro-states.txt"
  bad "核验4b WSL 发行版状态无法读取（wsl.exe -l -v 不可用）→ BLOCKED_ENV"
fi

# ---------- summary (single PASS exit; P0-1 fix: no undefined vars, no duplicate writes) ----------
python3 - "$OUT/precheck-v14.json" "$PASS_N" "${#FAILS[@]}" "${FAILS[@]}" <<'PY'
import json, sys, time
outp, npass, nfail = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
fails = sys.argv[4:]
res = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "pass_count": npass, "fail_count": nfail, "fails": fails,
       "S06_PRECHECK": "PASS" if (nfail == 0 and npass > 0) else "BLOCKED_ENV"}
json.dump(res, open(outp, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("S06_PRECHECK=" + res["S06_PRECHECK"])
PY
VERDICT=$(python3 -c "import json;print(json.load(open('$OUT/precheck-v14.json'))['S06_PRECHECK'])")
echo "S06_PRECHECK=$VERDICT" >> "$LOG"
[ "$VERDICT" = "PASS" ]
