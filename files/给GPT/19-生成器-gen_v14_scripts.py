# -*- coding: utf-8 -*-
"""gen_v14_scripts.py — generate g3_s06_precheck_v14.sh + g3_driver_v14.py from the frozen v1.3 files
(v1.3 FINAL files are read-only and never modified; v1.4 files are NEW files with independent names).
Changes (GPT建议137):
  precheck: header/OUT/LOG/precheck-v14.json; 核验0 -> v14 manifest + v1.3 FINAL script-unchanged guard;
            核验5 -> legacy builder availability (5a help/--network/--build-arg/server; 5b Dockerfile classic syntax + pinned base local);
            all other checks (1/2/3/4/4b/6/keepalive) verbatim identical to v1.3.
  driver:   STEPS["06"] -> ("g3-06-build-v14", 10800, 'bash "$EV/scripts/g3_build_v14.sh"'); rest verbatim identical."""
import hashlib, pathlib, sys
sys.stdout.reconfigure(encoding="utf-8")
EV = pathlib.Path(r"D:/desk-top/NVIDIA DGX Spark黑客松/ic27-tmp/g3-r3-20270101")
SC = EV / "scripts"

def rep(s, old, new, n=1):
    c = s.count(old)
    assert c == n, (c, old[:70])
    return s.replace(old, new)

# ---------------- precheck v14 ----------------
p = (SC / "g3_s06_precheck_v13.sh").read_text(encoding="utf-8")
p = rep(p,
"""#!/bin/bash
# G3 S06 v1.3 precheck (GPT建议128 §2.3 + GPT建议129 P0/P1 fixes): READ-ONLY, fail-closed.
# Never starts/stops/restarts/modifies Docker, proxy, network rules, budget monitor, watchdog, S1 or S2.
# Any unverifiable / mismatched item -> non-zero exit; the ONLY PASS exit is the final line.
set -u
EV="/mnt/d/desk-top/NVIDIA DGX Spark黑客松/ic27-tmp/g3-r3-20270101"
OUT="$EV/03-image/build-v13-precheck"; mkdir -p "$OUT"
FAILS=()
PASS_N=0
LOG="$OUT/precheck-v13.txt"
ok(){ PASS_N=$((PASS_N+1)); echo "PASS  $1" | tee -a "$LOG"; }
bad(){ FAILS+=("$1"); echo "FAIL  $1" | tee -a "$LOG"; }
echo "== G3 S06 v1.3 precheck (read-only; v1.3 rev2 per GPT建议129) ==" > "$LOG"
date -Iseconds >> "$LOG"
""",
"""#!/bin/bash
# G3 S06 v1.4 precheck (GPT建议137: S06 uses the LEGACY builder `DOCKER_BUILDKIT=0 docker build --network=host`):
# READ-ONLY, fail-closed. Never starts/stops/restarts/modifies Docker, proxy, network rules, budget monitor,
# watchdog, S1 or S2. Any unverifiable / mismatched item -> non-zero exit; the ONLY PASS exit is the final line.
# 核验 5 (v1.4): 5a legacy builder help/--network/--build-arg availability; 5b classic-builder read-only availability
# (Dockerfile.effective exists and has no BuildKit-only syntax; pinned base image present locally with RepoDigest).
# No buildx/BuildKit entitlement check is part of the v1.4 verdict (legacy builder has no entitlement concept).
set -u
EV="/mnt/d/desk-top/NVIDIA DGX Spark黑客松/ic27-tmp/g3-r3-20270101"
OUT="$EV/03-image/build-v14-precheck"; mkdir -p "$OUT"
FAILS=()
PASS_N=0
LOG="$OUT/precheck-v14.txt"
ok(){ PASS_N=$((PASS_N+1)); echo "PASS  $1" | tee -a "$LOG"; }
bad(){ FAILS+=("$1"); echo "FAIL  $1" | tee -a "$LOG"; }
echo "== G3 S06 v1.4 precheck (read-only; legacy builder per GPT建议137) ==" > "$LOG"
date -Iseconds >> "$LOG"
""")

p = rep(p,
"""# ---------- 核验 0: script version + SHA binding ----------
{
  echo "== 核验0 script SHA binding =="; date -Iseconds
  if [ -f "$EV/00-precheck/v13-script-sha256.txt" ]; then
    echo "-- bound manifest --"; cat "$EV/00-precheck/v13-script-sha256.txt"
    echo "-- sha256sum -c (from \\$EV) --"
    (cd "$EV" && sha256sum -c 00-precheck/v13-script-sha256.txt) 2>&1; echo "sha_c_rc=$?"
  else
    echo "BOUND_MANIFEST_MISSING"
  fi
  echo "-- actual new --"; sha256sum "$EV/scripts/g3_driver_v13.py" "$EV/scripts/g3_build_v13.sh" "$EV/scripts/g3_s06_precheck_v13.sh" 2>&1
  echo "-- original (must be unchanged) --"; sha256sum "$EV/scripts/g3_driver.py" "$EV/scripts/g3_build.sh" 2>&1
} > "$OUT/script-sha256-check.txt" 2>&1
SHA_C_RC=$(sed -n 's/^sha_c_rc=//p' "$OUT/script-sha256-check.txt" | tail -1)
ORIG_DRIVER=$(sha256sum "$EV/scripts/g3_driver.py" | awk '{print $1}')
ORIG_BUILD=$(sha256sum "$EV/scripts/g3_build.sh" | awk '{print $1}')
if [ -f "$EV/00-precheck/v13-script-sha256.txt" ] && [ "${SHA_C_RC:-1}" = "0" ]; then ok "核验0 新脚本 SHA 与 v13-script-sha256.txt 一致"; else bad "核验0 v13-script-sha256.txt 缺失或 sha256sum -c 失败"; fi
if [ "$ORIG_DRIVER" = "6fb08a1d7314df203ccfa569faa710b83a569b77f8073291ad7214c72ff0e2c2" ] && [ "$ORIG_BUILD" = "d8307cd9331ecdee646d1f4b9ff7547c57480ea6e068613f7059bd6575fa3719" ]; then ok "核验0 原脚本 SHA 不变（driver 6fb08a1d… / build d8307cd9…）"; else bad "核验0 原脚本 SHA 已变化"; fi
""",
"""# ---------- 核验 0: script version + SHA binding (v1.4) ----------
{
  echo "== 核验0 script SHA binding (v1.4) =="; date -Iseconds
  if [ -f "$EV/00-precheck/v14-script-sha256.txt" ]; then
    echo "-- bound manifest --"; cat "$EV/00-precheck/v14-script-sha256.txt"
    echo "-- sha256sum -c (from \\$EV) --"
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
""")

# 核验 5 block: from the marker comment to just before 核验 6 comment
start = p.index("# ---------- 核验 5: buildx / BuildKit + daemon-side network.host entitlement (P0-2) ----------")
end = p.index("# ---------- 核验 6: daemon resources (identity-based reconciliation, P1-4) ----------")
new5 = """# ---------- 核验 5: LEGACY builder availability (read-only; GPT建议137) ----------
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
grep -q '^Usage:  docker build \\[OPTIONS\\]' "$OUT/builder-check.txt" || LB=0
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

"""
p = p[:start] + new5 + p[end:]
# GPT138 P1-5: correct the distro-constraint wording (4b is a pre-start snapshot, not continuous monitoring; a stopped
# distro does NOT mean the shared netns sysctl values were restored; 核验4 live isolation params are the admission basis)
p = rep(p,
'  if [ "$DS_N" = "2" ] && [ "$DS_T" = "2" ] && [ "$BP_R" = "1" ]; then ok "核验4b WSL 发行版约束：Ubuntu-24.04 / docker-desktop 均 Stopped，bench-pilot-disposable Running（共享网络命名空间不受其他发行版 sysctl 影响）"; else bad "核验4b WSL 发行版约束不满足（Ubuntu-24.04/docker-desktop 非均 Stopped 或 bench-pilot 非 Running；stopped=$DS_N/$DS_T bench_running=$BP_R）→ BLOCKED_ENV"; fi',
'  if [ "$DS_N" = "2" ] && [ "$DS_T" = "2" ] && [ "$BP_R" = "1" ]; then ok "核验4b WSL 发行版约束（启动前快照，非 S06 全程监控）：Ubuntu-24.04 / docker-desktop 均 Stopped，bench-pilot-disposable Running（降低并发干扰风险的必要条件；发行版停止不代表共享网络参数已恢复，核验 4 实时隔离参数才是准入依据；S06 期间如其他发行版启动必须停止并重新核验）"; else bad "核验4b WSL 发行版约束不满足（Ubuntu-24.04/docker-desktop 非均 Stopped 或 bench-pilot 非 Running；stopped=$DS_N/$DS_T bench_running=$BP_R）→ BLOCKED_ENV"; fi')
p = p.replace("precheck-v13.json", "precheck-v14.json")
assert "precheck-v13" not in p, "stale v13 reference left in precheck v14"
(SC / "g3_s06_precheck_v14.sh").write_bytes(p.encode("utf-8"))

# ---------------- driver v14 ----------------
d = (SC / "g3_driver_v13.py").read_text(encoding="utf-8")
d = rep(d,
'''"""G3 step driver v1.3 (supervision template v1.2 FINAL + GPT建议128 S06 changes): run one Sxx step
inside systemd scope with startup barrier + watchdog + S1 + S2 (S00-S12) or seal mode (S13: scope+watchdog only).
v1.3 changes vs g3_driver.py: STEPS["06"] -> unit g3-06-build-v13 / OS 10800 / g3_build_v13.sh; adds a
scope-external READ-ONLY zombie observer thread (50ms /proc sampling of cgroup.procs; no shell, no signals)."""''',
'''"""G3 step driver v1.4 (supervision template v1.2 FINAL + GPT建议128 S06 changes + GPT建议137 legacy builder):
run one Sxx step inside systemd scope with startup barrier + watchdog + S1 + S2 (S00-S12) or seal mode (S13:
scope+watchdog only). v1.4 changes vs g3_driver_v13.py: STEPS["06"] -> unit g3-06-build-v14 / OS 10800 /
g3_build_v14.sh (legacy builder DOCKER_BUILDKIT=0 docker build --network=host); everything else verbatim identical
to v1.3 (scope-external READ-ONLY zombie observer 50ms /proc sampling; no shell, no signals)."""''')
d = rep(d,
''' "06": ("g3-06-build-v13", 10800, 'bash "$EV/scripts/g3_build_v13.sh"'),''',
''' "06": ("g3-06-build-v14", 10800, 'bash "$EV/scripts/g3_build_v14.sh"'),''')
assert "build-v13" not in d and "g3_build_v13" not in d
(SC / "g3_driver_v14.py").write_bytes(d.encode("utf-8"))

for f in ("g3_s06_precheck_v14.sh", "g3_driver_v14.py", "g3_build_v14.sh"):
    b = (SC / f).read_bytes()
    print(f, len(b), hashlib.sha256(b).hexdigest())
