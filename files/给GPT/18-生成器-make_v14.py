# -*- coding: utf-8 -*-
"""make_v14.py — derive the v1.4 DRAFT taskbook from the frozen v1.3 FINAL taskbook (GPT建议137).
v1.3 FINAL is read-only and never modified; v1.4 is a NEW file (草案, NOT frozen, NOT authorized).
Scope: S06 only — legacy builder `DOCKER_BUILDKIT=0 docker build --network=host`; §3.10 new; §5.2/§7.2/precheck 5/
核验0/§3.6/§8/§9⑦/§10.1–10.3/footer; §2.10 D7; §3.4 scope wording; §3.9 item 5/7/10."""
import hashlib, pathlib, sys
sys.stdout.reconfigure(encoding="utf-8")
ARENA = pathlib.Path(r"D:/desk-top/NVIDIA DGX Spark黑客松/假期计划/阿里云Agent攻防挑战赛")
EV = pathlib.Path(r"D:/desk-top/NVIDIA DGX Spark黑客松/ic27-tmp/g3-r3-20270101")
SC = EV / "scripts"
SRC = ARENA / "外部Docker试跑-阶段B-G3-第2题FlagCommand单题任务书-v1.3-FINAL-20270101.md"
DST = ARENA / "外部Docker试跑-阶段B-G3-第2题FlagCommand单题任务书-v1.4-草案-20270101.md"
t = SRC.read_text(encoding="utf-8")

def sha(p): return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
S_DRV = sha(SC / "g3_driver_v14.py")
S_BLD = sha(SC / "g3_build_v14.sh")
S_PRE = sha(SC / "g3_s06_precheck_v14.sh")
S_MAN = sha(EV / "00-precheck/v14-script-sha256.txt")

def rep(s, old, new, n=1):
    c = s.count(old)
    assert c == n, (c, old[:80])
    return s.replace(old, new)

# ---------- 1. title ----------
t = rep(t,
"# 外部 Docker 试跑 · 阶段 B · G3 第 2 题 Flag Command 单题任务书（**v1.3 FINAL · 已冻结**；不构成执行授权；基于 v1.2 FINAL 按 GPT建议127/128 修订、GPT建议129 P0/P1 修订、GPT建议130 裁定落实、GPT建议131 R4-01~R4-04 小修、GPT建议132 R5-01~R5-02 小修：仅 S06 局部）· 2027-01-01",
"# 外部 Docker 试跑 · 阶段 B · G3 第 2 题 Flag Command 单题任务书（**v1.4 草案 rev3 · 未冻结 · 未授权**；不构成执行授权；基于 v1.3 FINAL 按 GPT建议137 作 S06 局部修订：经典构建器 `DOCKER_BUILDKIT=0 docker build --network=host`；按 GPT建议138 小修：代理日志按本次构建增量判定 / 资源快照 fail-closed / 成功证据门补全；按 GPT建议139 小修：代理日志身份与连续性 + CONNECT↔连接结束事件关联 / 资源快照逐行内容校验与 stderr 处理）· 2027-01-01")

# ---------- 2. status line (whole line) ----------
lines = t.split("\n")
idx = [i for i, l in enumerate(lines) if l.startswith("> 状态：**v1.3 FINAL · 已冻结（")]
assert len(idx) == 1
lines[idx[0]] = ("> 状态：**v1.4 草案 rev3 · 未冻结 · 未授权（GPT建议137 批准启动 v1.4 修订、GPT建议138 小修后、GPT建议139 对 P0-1/P0-2 再补严后；仅文档；不构成执行授权；基于 v1.3 FINAL（GPT建议133）按 GPT建议137 作 S06 局部修订："
                 "S06 改用经典构建器 `DOCKER_BUILDKIT=0 docker build --network=host`；按 GPT建议138 修正证据门：代理摘要只按本次构建增量、资源快照失败 fail-closed（UNKNOWN 绝不为 0）、cache_hits_recorded 与 RUN 执行证据纳入成功门、build-context 前置检查、入口描述统一、发行版约束措辞纠正；按 GPT建议139 再补严：代理日志身份与连续性（dev/ino/bytes/sha256/前缀一致，轮转/替换/截断/前缀不一致 → INCOMPLETE）与 CONNECT↔连接结束事件关联（配对窗口内且记录字节；允许 CONNECT 存在但无法配对 → ASSOCIATION_UNVERIFIED，不得 PASS）；资源快照逐行内容校验（容器/images/df/ss 不允许静默跳过异常行；rc=0 但 stderr 非空 → 失败；任一内容无法完整解析 → snapshots_complete=false、残留 UNKNOWN）；"
                 "v1.3 FINAL 与全部历史证据保持冻结只读；S06 v1.4 未授权、不得启动；v1.4 不继承 v1.3/v1.2 授权；v1.4 复核、冻结与用户新授权完成前 S06 保持停止）**。")
t = "\n".join(lines)

# ---------- 3. 依据 ----------
t = rep(t,
"（GPT建议133 内容审查通过、可冻结，2027-01-01）。",
"（GPT建议133 内容审查通过、可冻结，2027-01-01）；ZCode v1.4 草案包（GPT建议137 批准启动 v1.4 修订，2027-01-01）；ZCode v1.4 草案小修包（GPT建议138 NEEDS SMALL REVISION：P0-1/P0-2/P1-1~P1-5，2027-01-01）；ZCode v1.4 草案 rev2 包（GPT建议139：P0-1/P0-2 需补严，P1-1~P1-5 通过；事件 E 不批准恢复/新 keepalive；S12/S13 阻塞项确认保留，2027-01-01）。")

# ---------- 4. 冻结许可 (append v1.4 changelog paragraph at end of line 5) ----------
t = rep(t,
"**v1.3 FINAL = GPT建议133（内容审查通过、可冻结；FINAL 文件名与 SHA 回填后冻结归档）**。",
"**v1.3 FINAL = GPT建议133（内容审查通过、可冻结；FINAL 文件名与 SHA 回填后冻结归档）**。**v1.4 草案（GPT建议137，2027-01-01）**：v1.3 FINAL 因 entitlement R-D（`BLOCKED_ENV`）从未授权/未执行；GPT 批准 P1/P2 经典构建器探针：P1 PASS（smoke rc=0 1.34 s），P2 首跑因 rp_filter 漂移失败（遗留容器 1ebea43c7e05 已按 GPT136 授权删除），事件 D 一次性隔离恢复后 P2 复测 PASS（rc=0 3.33 s；proxy.log `CONNECT pypi.org:443 decision allowed status 200`；无 upstream_error/502；清理与资源基线 diff 空）；GPT建议137：P2 PASS 接受、verify 更正方式有条件接受、批准启动 v1.4 修订（一次完整修订）。v1.4 修订：§5.2 S06 改用经典构建器 `DOCKER_BUILDKIT=0 docker build --network=host ...`（无 buildx/`--allow`/`--load`/entitlement）；§7.2 说明经典构建器路径、实测证据与限制；precheck 核验 5 改为经典构建器可用性（5a 帮助/`--network string`/`--build-arg`/server 版本；5b `Dockerfile.effective` 无 BuildKit-only 语法 + pinned base 本地存在）；证据字段适配 legacy builder 输出（`Successfully built`/`Successfully tagged`/`Step N/M`/`Running in`/`Removed/Removing intermediate container`/`Using cache`）、镜像 ID 交叉核对、缓存语义、失败/超时/部分镜像/中间容器残留语义；版本绑定更新构建器类型/命令/证据要求；授权草案更新任务书名称/SHA/执行边界；SHA 链全部重算；事件 D verify 脚本 awk 边界修复 + 两类测试（正常结束只解析该段；缺分隔符/顺序异常 fail-closed）。**v1.4 草案 = 未冻结、未授权**；v1.4 复核、冻结与用户新授权完成前 S06 保持停止。**v1.4 草案 rev2（GPT建议138 小修，2027-01-01）**：GPT138 复核 v1.4 草案（NEEDS SMALL REVISION；主体设计通过，证据门需修正，暂不进入 FINAL 冻结）：P0-1 代理摘要按本次构建增量（构建前记录 proxy.log 行数/字节/SHA/最后一条；构建后只提取新增记录 proxy-delta.jsonl；proxy-summary.json 只判 delta：delta 无 CONNECT allowed status=200 → `NETWORK_NOT_EXERCISED`（不得 PASS，不得用历史 P2 记录）；缓存边界：网络 RUN 全命中缓存 → NETWORK_NOT_EXERCISED → `BUILD_OK_WITH_CACHE_HITS` 且 `network_verified=false`，不得声称本次 S06 已验证网络链路）；P0-2 资源快照 fail-closed（ss/containers/images/df 前后快照保存 rc/stderr、校验表头与格式 → `snapshot-status.json`；采集失败/超时/格式异常 → 残留 `UNKNOWN`（绝不为 0）→ `BUILD_EVIDENCE_GATE_FAILED`）；P1-1 `cache_hits_recorded` 纳入成功门（整数且 ≥0；缺失/不可解析/负 → 证据门失败；`BUILD_OK` 仅在缓存命中可靠确认且为 0 时产生）；P1-2 `run_execution_evidence` 纳入成功门（`running_in_count≥1` 或 `run_steps_cached≥1` 且 ≤ `run_steps_total`；全缓存 RUN 标为未实际执行 `run_not_executed_steps`）；P1-3 build-context 存在性检查前移至 precheck 5b；构建前阻断分支统一写结构化 `BUILD_RESULT=BLOCKED_ENV`；P1-4 统一入口描述（Driver 调用 build 脚本；build 脚本在任何 docker build 前先执行 precheck）；P1-5 纠正发行版约束措辞（核验 4b 是启动前快照，非全程监控；发行版停止不代表共享网络参数已恢复；核验 4 实时隔离参数才是准入依据；S06 期间如其他发行版启动须停止并重新核验）。GPT138 同时裁定：事件 D verify 修复**接受**；keepalive 记录**接受**（墙钟与 uptime 差异标为未解释的时钟域差异；不以 00:10:33 单独作为剩余证明；运行时以新鲜身份核验+剩余时间计算为准，<10920 s → `BLOCKED_ENV`；新 keepalive 另行单独授权）；S12/S13 **现在不修改**，保留为下游阻塞项（S07–S13 授权前完成接口/路径/镜像 ID/报告读取联合审查）。**v1.4 草案 rev2 = 未冻结、未授权**；S06 继续停止。**v1.4 草案 rev3（GPT建议139 对 P0-1/P0-2 再补严，2027-01-01）**：GPT139 复核 rev2（暂不通过最终冻结）：任务书主体与经典构建器路线通过；P1-1~P1-5 通过；**P0-1 代理增量证据需补严**（记录了身份但未验证连续性；代理请求与本次 RUN 未建立关联）；**P0-2 资源快照完整性需补严**（逐行内容校验不足，异常行被静默忽略）；事件 E 隔离恢复与新 keepalive **本轮均不批准**（根因 UNKNOWN，先做只读来源调查；不重新跑预检绕过 BLOCKED_ENV；不启动 S06）；S12/S13 下游阻塞项确认保留。rev3 只改 P0-1/P0-2：① 代理日志身份与连续性——构建前记录 `dev/ino/bytes/lines/sha256/ts/最后一条`；构建后重新采集并核对 `dev/ino` 未变、`after_bytes≥before_bytes`、构建前字节前缀 SHA-256 与构建后文件前缀一致；delta 改按字节偏移提取（`tail -c +$((before_bytes+1))`）；轮转/替换/截断/前缀不一致 → `INCOMPLETE`（绝不 PASS）；② CONNECT↔连接结束事件关联——允许 `CONNECT status=200` 与同 target 的连接结束事件按 `|end_ts − duration_s − connect_ts| ≤ 5 s` 配对且落在构建窗口 `[before_ts, after_ts+1s]` 内，记录 `pair_delta_s`/双向字节/事件类型；`PASS` 须至少 1 对已验证；有允许 CONNECT 但无法配对 → `ASSOCIATION_UNVERIFIED`（绝不 PASS）；无允许 CONNECT → `NETWORK_NOT_EXERCISED`；历史 P2 记录永远不能替代；③ 资源快照逐行内容校验——容器每个非空数据行必须匹配十六进制 ID 前缀（不允许静默跳过）；images 行须 ≥6 字段且含 `sha256:`；df 须含四个 section 与各表头/行结构；ss 行须 Netid + ≥5 字段；`rc=0` 但 stderr 非空 → 失败；任一内容无法完整解析 → `snapshots_complete=false`、容器残留 `UNKNOWN`（绝不为 0）；④ 证据门同步（`proxy_status_reason`/`proxy_identity_unchanged`/`proxy_prefix_consistent`/`proxy_paired_verified_count`/`proxy_unpaired_allowed_count` 写入 gate 与 build-result）。**v1.4 草案 rev3 = 未冻结、未授权**；S06 继续停止。")

# ---------- 5. §2.10 heading + D7 ----------
t = rep(t,
"### 2.10 基线修订、已披露偏离与新 run 边界（GPT107/108/121/127/128 裁定；D1/D2/D3/D4/D5/D6）",
"### 2.10 基线修订、已披露偏离与新 run 边界（GPT107/108/121/127/128/137/138/139 裁定；D1/D2/D3/D4/D5/D6/D7）")
t = rep(t,
"原 `g3_driver.py` `6fb08a1d7314df203ccfa569faa710b83a569b77f8073291ad7214c72ff0e2c2`、原 `g3_build.sh` `d8307cd9331ecdee646d1f4b9ff7547c57480ea6e068613f7059bd6575fa3719` 不变。\n",
"原 `g3_driver.py` `6fb08a1d7314df203ccfa569faa710b83a569b77f8073291ad7214c72ff0e2c2`、原 `g3_build.sh` `d8307cd9331ecdee646d1f4b9ff7547c57480ea6e068613f7059bd6575fa3719` 不变。\n"
"- **D7（v1.4 S06 经典构建器路线，GPT建议137）**：v1.3 FINAL（GPT建议133 冻结）因 entitlement R-D（`BLOCKED_ENV`）无法通过 precheck 5b，S06 v1.3 从未授权/未启动。按 GPT 批准执行只读探针：**P1 PASS**（`DOCKER_BUILDKIT=0 docker build --network=host` 最小 smoke，rc=0 1.34 s）；**P2 首跑失败**（执行前未检查 rp_filter：all=2 → 代理 `upstream_error` TimeoutError/502；遗留中间容器 `1ebea43c7e05`）；**事件 D 一次性隔离恢复**（GPT136 阶段 A，2027-01-01 21:37:10 rc=0；verify 脚本 awk 边界 bug → 原始 `isolation-recovery-event-D.json` `ten_items_pass=false` 保持原样，只读 recheck 10/10 更正）；**P2 复测单次 PASS**（21:37:53，build rc=0 3.33 s，`proxy.log` `CONNECT pypi.org:443 decision allowed status 200`，无 `upstream_error`/502，清理与资源基线 diff 空；证据 `03-image/probe-legacy-20270101T211838/`、`03-image/probe-legacy-p2-retry-20270101T213753/`）。**GPT建议137 裁定**：P2 复测结果接受为 PASS；verify 脚本缺陷及更正方式有条件接受（awk 边界须修复并增加至少两类测试；原始 JSON 的 `false` 不得删除/覆盖/改写为 `true`）；**批准启动 v1.4 修订**。v1.4 仅修订 S06：经典构建器 `DOCKER_BUILDKIT=0 docker build --network=host`（无 buildx/`--allow`/`--load`/entitlement）；新增独立脚本 `g3_driver_v14.py` / `g3_build_v14.sh` / `g3_s06_precheck_v14.sh`；v1.3 FINAL 及历史证据全部只读保留；v1.4 不继承 v1.3/v1.2 授权；v1.4 复核、冻结与用户新授权完成前 S06 保持停止。**v1.4 脚本 SHA 绑定（草案实际计算值；冻结后重算回填）**：`g3_driver_v14.py` `%s`；`g3_build_v14.sh` `%s`；`g3_s06_precheck_v14.sh` `%s`；清单 `00-precheck/v14-script-sha256.txt` `%s`；v1.3 FINAL 脚本 `g3_driver_v13.py` `9255b9f1dd768e04e8d22dd5f2d00e9e39a40abcf5b02a296ef9f156c8e60f15` / `g3_build_v13.sh` `47c1d965c23e7d7558495467898124340acfbbfd284af40e638c338bf6c64257` / `g3_s06_precheck_v13.sh` `7ce82e2f7aa918cd23504e3eb0b912b7084c7e84daba5553cc3eac7f50891d87` 不变；原 `g3_driver.py` `6fb08a1d7314df203ccfa569faa710b83a569b77f8073291ad7214c72ff0e2c2` / `g3_build.sh` `d8307cd9331ecdee646d1f4b9ff7547c57480ea6e068613f7059bd6575fa3719` 不变。\n" % (S_DRV, S_BLD, S_PRE, S_MAN))

# ---------- 6. §3.4 scope wording ----------
t = rep(t,
"- scope 只约束 WSL 进程树，不约束 dockerd / 容器 / BuildKit 构建工作（在 `docker.service` cgroup）。",
"- scope 只约束 WSL 进程树，不约束 dockerd / 容器 / 构建工作（v1.4 经典构建器的 dockerd 与中间容器在 `docker.service` cgroup；v1.3 历史为 BuildKit 构建工作）。")

# ---------- 7. §3.6 S06 time budget ----------
t = rep(t,
"""**S06 v1.3 时间预算（GPT建议128）**：

- systemd scope：`RuntimeMaxSec=10800`（3 小时）。
- 构建命令：`timeout --signal=TERM --kill-after=45s 10740s docker buildx build ...`。""",
"""**S06 v1.4 时间预算（GPT建议128 继承；v1.4 构建命令为经典构建器）**：

- systemd scope：`RuntimeMaxSec=10800`（3 小时）。
- 构建命令：`timeout --signal=TERM --kill-after=45s 10740s env DOCKER_BUILDKIT=0 docker build --network=host ...`。""")

# ---------- 8. §3.9 item 5/7/10 ----------
t = rep(t,
"5. v1.3 新脚本使用独立文件名和 SHA-256 绑定文件（`00-precheck/v13-script-sha256.txt`、`00-precheck/v13-version-binding.json`）。",
"5. v1.3 新脚本使用独立文件名和 SHA-256 绑定文件（`00-precheck/v13-script-sha256.txt`、`00-precheck/v13-version-binding.json`）；v1.4 同理使用 `00-precheck/v14-script-sha256.txt`、`00-precheck/v14-version-binding.json`（v1.3 文件保留只读）。")
t = rep(t,
"7. 因此 S06 开始前必须执行 `g3_s06_precheck_v13.sh`，重新确认预算监控、Docker Engine、BUILD 代理、G1 隔离、BuildKit 和 daemon 资源状态。",
"7. 因此 S06 开始前必须执行 `g3_s06_precheck_v14.sh`（v1.3 为 `g3_s06_precheck_v13.sh`，v1.3 未授权未执行），重新确认预算监控、Docker Engine、BUILD 代理、G1 隔离、经典构建器（v1.3 为 BuildKit）和 daemon 资源状态。")
t = rep(t,
"10. 本版本授权仅覆盖一次 S06 v1.3 重试；S06 PASS 后 S07–S13 仍须取得新的明确授权。",
"10. 本版本授权仅覆盖一次 S06 v1.4 执行；S06 PASS 后 S07–S13 仍须取得新的明确授权（含 §3.10 下游衔接修订）。")

# ---------- 9. new §3.10 before S1 rules ----------
sec310 = """### 3.10 v1.4 S06 修订（经典构建器路线，GPT建议137）与下游衔接

v1.4 仅针对 run `g3-r3-20270101` 的 S06 构建步骤作局部修订（相对 v1.3 FINAL），不重新执行 Gate 0、Gate A、S00–S05，不修改 v1.3 FINAL 与任何历史证据。

1. v1.3 FINAL（`外部Docker试跑-阶段B-G3-第2题FlagCommand单题任务书-v1.3-FINAL-20270101.md`，SHA `049f37be…f804d6`）保持冻结只读；v1.3 三个脚本（`g3_driver_v13.py` / `g3_build_v13.sh` / `g3_s06_precheck_v13.sh`）及 `00-precheck/v13-script-sha256.txt` / `v13-version-binding.json` / `v13-entitlement-evidence-rule.json` / v1.3 授权草案 / v1.3 草案与冻结归档全部只读保留，不覆盖、不删除、不重写。
2. S06 v1.4 使用**经典构建器（legacy builder）**：`DOCKER_BUILDKIT=0 docker build --network=host`；不使用 buildx、不使用 `--allow network.host`、不使用 `--load`、不涉及 entitlement。v1.3 的 entitlement R-D / 规则文件不适用于 v1.4 判定（文件保留为历史）。
3. v1.4 新脚本使用独立文件名与独立 SHA-256 绑定（`00-precheck/v14-script-sha256.txt`、`00-precheck/v14-version-binding.json`）；核验 0 同时校验 v1.4 新脚本、v1.3 FINAL 脚本不变、原 v1.2 脚本不变。
4. S06 v1.4 仍为**一次**执行；任何失败（含超时、部分镜像、中间容器残留、证据门失败）均停止并交 GPT 复核；不得自行重复第二次。v1.4 不继承 v1.3/v1.2 任何授权；须用户针对 v1.4 任务书与三个 v14 脚本精确 SHA-256 重新授权。
5. **下游衔接检查（GPT建议137 ④；GPT建议138 §四 裁定：现在不修改 S12/S13，保留为下游阻塞项）**：
   - S07 `g3_compose_effective.py`（未授权、未运行）：生成 `04-compose/Dockerfile.effective` 与 `/root/g3-r3/build-context/`；`Dockerfile.effective` 已存在且为经典语法（FROM/RUN/WORKDIR/COPY/EXPOSE/ENV/ENTRYPOINT；无 `--mount`/`--secret`/`--ssh`/`RUN --network`/heredoc/`# syntax=`）；v1.4 不改 S07。
   - S08 `g3_container_phases.sh`（未授权、未运行）：`docker run ... bench-pilot-flagcmd/web_flag:g3`；经典构建器 `-t bench-pilot-flagcmd/web_flag:g3` 生成同名 tag，镜像 inspect/架构/大小核验与 v1.3 相同（`docker image inspect`）；v1.4 不改 S08。
   - **下游阻塞项（GPT建议138 §四；v1.4 不修改未授权的 S12/S13；未来 S07–S13 授权前必须完成接口字段、文件路径、镜像 ID 和报告读取逻辑的联合审查）**：
     | 组件 | 当前问题 | 后续要求（S07–S13 授权前） |
     |---|---|---|
     | `g3_engine_stop.sh`（S12） | `BUILT_ID_FILE` 指向 `03-image/build/built-image-id.txt`（v1.2 路径） | 改为与 v1.4 实际输出一致（`03-image/build-v14/built-image-id.txt`） |
     | `g3_make_report.py`（S13 报告） | 读取旧 `03-image/build/build-result.txt` | 改读 `03-image/build-v14/build-result.txt` |
     | `g3_make_report.py`（S13 报告） | 读取旧 `proxy-hosts.json` | 适配 `proxy-summary.json`（delta 语义） |
   - 构建输出解析/失败清理/镜像 inspect/证据采集均已按经典构建器适配（`g3_build_v14.sh`）；v1.4 的 precheck 与 build 不再存在对 buildx/BuildKit 的判定依赖（buildx 版本仅在 precheck 中作信息记录）。
6. 事件 D 一次性隔离恢复授权已消耗（GPT136 阶段 A，2027-01-01 21:37:10 执行一次）；以后环境再次漂移不得直接重跑恢复脚本，须新的单独授权；§2.2 仅规定只读核验。
7. 事件 D verify 脚本 awk 边界修复与测试（GPT建议137 §2）：`_gateB-helper/g3_isolation_verify_lib.sh`（有界 + fail-closed 解析：要求 `-- ip route show table 100 --` 在 IPv6 段之前、`-- proxy listen 18080 --` 为预期终止分隔符；缺头/重复头/缺终止分隔符/意外终止符/顺序异常均 `FAIL_CLOSED:<reason>` 且不输出跨段数据）；`wsl_isolation_recovery_eventD.sh` 已改用该库（事后工具修订，不重跑）；测试 `test_g3_isolation_verify_lib.sh` 两类以上用例（正常结束只解析该段；缺终止分隔符/顺序异常/意外终止符/缺头/重复头 fail-closed）在 WSL 只读运行 **8/8 PASS**（`_gateB-helper/isolation_verify_awk_tests.out.txt`）；原始 `isolation-recovery-event-D.json` 的 `ten_items_pass=false` 保持原样，最终报告同时引用原始记录与独立复核记录（recheck 10/10），说明前者是解析器误报。
8. **keepalive 约束（不属 v1.4 任务书授权；GPT建议138 §六 裁定：接受记录方式，保留时钟域疑点）**：现有 keepalive v1.3（PID 4476，cmdline `g3-r3-keepalive-v13-20270101 21600`，starttime ticks 1121920，2027-01-01 18:10:33 启动、记录到期 2027-01-02 00:10:33）按 GPT建议130 ②/131 不续期、不重启、不另起第二个；precheck 要求剩余 ≥ 10920 s（v1.3 冻结公式：`/proc/uptime` − starttime ticks/CLK_TCK）。**实测（v1.4 干跑 #1，2027-01-01 21:51:21）：keepalive 核验 PASS，remain_s=12590**（同一时刻 `/proc/uptime`=20249 s、`ps ELAPSED`=9029 s；WSL VM uptime 与墙钟存在差异，记录 start_wall 18:10:33 与 uptime 推算启动时间 19:21:11 不一致——v1.4 不修改 keepalive 核验公式）。**GPT138 裁定**：保留 v1.3 的 uptime/starttime 公式，不在 v1.4 擅自修改；墙钟时间不一致明确标为**未解释的时钟域差异**；不能将记录中的 00:10:33 到期时间单独当作剩余有效时间的证明；真正执行 S06 时以当时新鲜的身份核验和剩余时间计算为准；剩余 < 10920 s 必须 `BLOCKED_ENV`；如需新 keepalive，必须另行单独授权（不得续期、重启或另起第二个 PID 4476 实例）。
9. **v1.4 草案 rev2 小修（GPT建议138 NEEDS SMALL REVISION）**：① P0-1 代理摘要只按本次构建增量判定（`proxy-before.txt` 记录构建前 `proxy.log` 行数/字节/SHA/最后一条；构建后 `proxy-delta.jsonl` 仅含新增行；`proxy-summary.json` 的 `mode=delta`、`before_lines/after_lines/delta_lines/delta_sha256`；delta 无 `CONNECT decision=allowed status=200` → `NETWORK_NOT_EXERCISED`，绝不 PASS，历史 P2 记录不得满足证据门；记录连接结束事件与字节流量）；缓存边界：网络 RUN 全命中缓存 → `NETWORK_NOT_EXERCISED` → `BUILD_OK_WITH_CACHE_HITS` 且 `network_verified=false`，不得声称本次 S06 已验证网络链路；`cache_hits=0` 且 `NETWORK_NOT_EXERCISED` → `BUILD_EVIDENCE_GATE_FAILED`；② P0-2 资源快照 fail-closed（`ss/containers/images/df` 前后快照各自保存 `.rc`/`.err`、校验表头与格式 → `snapshot-status.json`；任一采集失败/超时/格式异常 → `snapshots_complete=false`、残留 `UNKNOWN`（绝不为 0）→ `BUILD_EVIDENCE_GATE_FAILED`）；③ P1-1 `cache_hits_recorded` 纳入成功门（整数且 ≥0；缺失/不可解析/负 → 证据门失败；`BUILD_OK` 仅在缓存命中可靠确认且为 0 时产生）；④ P1-2 `run_execution_evidence` 纳入成功门（`running_in_count≥1` 或 `run_steps_cached≥1` 且 `run_steps_cached≤run_steps_total`；记录 `run_steps_total/run_steps_cached/run_not_executed_steps`）；⑤ P1-3 `build-context` 存在性检查前移至 precheck 5b；构建前阻断分支统一写结构化 `BUILD_RESULT=BLOCKED_ENV`；⑥ P1-4 统一入口描述：Driver 调用 build 脚本，build 脚本在任何 docker build 前首先执行 precheck（不重复执行）；⑦ P1-5 纠正发行版约束措辞（核验 4b 为启动前快照、非全程监控；发行版停止不代表共享网络参数已恢复；核验 4 实时隔离参数才是准入依据；S06 期间如其他发行版启动须停止并重新核验）。GPT138 另裁定：事件 D verify 修复**接受**；keepalive 记录**接受**；S12/S13 现在不修改、保留为下游阻塞项；v1.4 FINAL 冻结暂不批准；S06 未授权。
10. **环境事件 E（rp_filter 第三次漂移，只读观测，未恢复；2027-01-01 22:28:26）**：v1.4 预检只读沙箱干跑 #4（22:28:26，OUT=/tmp，非 S06）观测到 `核验4 FAIL: rp_filter_all_eth0=20(exp 00)`（all=2、eth0=0；干跑 #3 21:53:59 时仍 0/0、核验 4 PASS）；同时 `核验4b WSL_LIST_UNAVAILABLE`（发行版内 wsl.exe 不可用）、`keepalive remain=10357 < 10920` FAIL、`核验1` FAIL（预期）。旁证（只读）：`D:\\WSL\\Ubuntu-24.04\\ext4.vhdx` mtime **2027-01-01 21:56:11**（Ubuntu-24.04 约 21:56:11 被启动/写入）；22:29:11 Windows 侧 `wsl.exe -l -v`：Ubuntu-24.04 Stopped、docker-desktop Stopped、bench-pilot Running；其余隔离项 rule100=1、table100_default=1、main_default=0、IPv6 仅 fe80::/64、代理 1442 监听 127.0.0.1:18080、dockerd 1000。ZCode 自事件 D 以来仅 `wsl.exe -d bench-pilot-disposable -e bash -c` 调用（事件 D 解析器测试 21:44、干跑 #1–#4、只读状态采集），无 Ubuntu-24.04 启动命令；启动来源按证据 **UNKNOWN**。**未执行隔离恢复脚本**（六-A / 事件 C / 事件 D 一次性授权均已消耗；再次恢复须新的单独授权；§2.2 仅只读核验）；未改任何状态。证据 `00-precheck/gateB-pre-s00/isolation-drift-eventE-20270101T222843/`（`isolation-drift-event-E.json`、`note.md`、`wsl-distro-states.txt`、`live-state.txt`、`vhdx-mtime.txt`）。**GPT建议139 §三 裁定**：事件 E 根因仍 UNKNOWN → **本轮不批准新的隔离恢复授权、不批准新 keepalive**；建议先做只读来源调查（Ubuntu-24.04 启动来源/自动启动机制/其他程序触发 WSL；不得仅凭 VHDX mtime 认定启动者）；**不执行隔离恢复、不启动新 keepalive、不重新跑预检来尝试绕过 `BLOCKED_ENV`、不启动 S06**；如后续确认恢复确有必要，再单独提交绑定脚本 SHA `63eac81f…` 的授权请求；新 keepalive 亦待恢复条件明确后单独提交（明确时长、唯一实例、身份记录和剩余时间门槛）。结论：S06 保持 `BLOCKED_ENV`/停止。
11. **v1.4 草案 rev3 小修（GPT建议139：只针对 P0-1/P0-2 补严）**：① P0-1 代理日志身份与连续性——`proxy_before()` 记录构建前 `proxy.log` 的 `dev`/`ino`/`bytes`/`lines`/`sha256`/`ts`/最后一条（`proxy-before.txt`、`proxy-before.bytes`、`proxy-before.lines`）；构建后 `proxy_delta_summary()` 重新采集 `dev`/`ino`/`bytes`/`lines`/`sha256`（`proxy-after.txt`），并计算构建前字节前缀 SHA-256（`proxy-prefix.bin`）与按字节偏移提取的 delta（`tail -c +$((before_bytes+1))` → `proxy-delta.jsonl`）；核对 `identity_unchanged`（dev+ino 相同）与 `prefix_consistent`（前缀 SHA-256 == before sha256）；轮转/替换（身份变化）、截断（after_bytes < before_bytes）、前缀不一致（日志被重写）、before/after 元数据缺失 → 一律 `INCOMPLETE`（绝不 PASS）；② CONNECT↔连接结束事件关联——对每条 delta 内 `CONNECT decision=allowed status=200`（目标 ∈ allowlist）按同 target 与连接结束事件（`normal_eof`/`idle_timeout_close`/`relay_error`）配对：`|(end_ts − duration_s) − connect_ts| ≤ 5 s` 且 `connect_ts`/`end_ts` 落在构建窗口 `[before_ts, after_ts+1s]` 内；记录 `pair_delta_s`、`end_event`、`bytes_client_to_upstream`/`bytes_upstream_to_client`、`in_window`；`PASS` 须至少 1 对已验证；有允许 CONNECT 但无法配对 → `ASSOCIATION_UNVERIFIED`（绝不 PASS）；无允许 CONNECT → `NETWORK_NOT_EXERCISED`；历史 P2 记录永远不能替代，代理上出现其他请求也不能自动变成 PASS；③ P0-2 资源快照逐行内容校验——容器快照每个非空数据行必须匹配 `^[0-9a-f]{12,64}\\s+\\S+`（不再静默跳过异常行，`bad_lines` 记录）；images 数据行须 ≥6 字段且含 `sha256:`；df 须含 `Images/Containers/Local Volumes/Build cache usage:` 四个 section 与各自表头/行结构；ss 数据行须首列 Netid 且 ≥5 字段；`rc=0` 但 stderr 非空 → 失败（`stderr_nonempty`）；任一内容无法完整解析 → `snapshots_complete=false`、容器残留 `residual_status=UNKNOWN`/`residual_containers=null`（绝不为 0）；④ 证据门同步：`proxy_status_reason`、`proxy_identity_unchanged`、`proxy_prefix_consistent`、`proxy_paired_verified_count`、`proxy_unpaired_allowed_count` 写入 `build-evidence-gate.json` 与 `build-result.txt`；`network_evidence_ok` 仅接受 `PASS`（已配对）或 `NETWORK_NOT_EXERCISED` 且 `cache_hits>0`（`network_verified=false`）；`ASSOCIATION_UNVERIFIED`/`INCOMPLETE`/`FAIL` → `BUILD_EVIDENCE_GATE_FAILED`。单元测试（Windows Python，无 WSL/Docker）：`_gateB-helper/test_v14_gate_logic.py` 从 `g3_build_v14.sh` 提取三段内嵌 python 对合成夹具运行 **19/19 PASS**（P0-1 身份/前缀/截断/配对/窗口/关联失败/意外目标；P0-2 有效夹具/容器异常行/stderr 非空/images 异常行/df 缺节/ss 异常行/残留 0/1/UNKNOWN/防御性 UNKNOWN）。

"""
t = rep(t, "### S1 OP_ZOMBIE_DETECTED 调查规则（GPT建议128）", sec310 + "### S1 OP_ZOMBIE_DETECTED 调查规则（GPT建议128）")

# ---------- 10. §5.2 S06 build block ----------
b_start = t.index("- **S06 build v1.3（GPT建议127/128；F-3 GPT100 裁定边界保留）**：")
b_end = t.index("  **S06 前置核验（`g3_s06_precheck_v13.sh`")
new_build = """- **S06 build v1.4（GPT建议137：经典构建器；GPT建议127/128 时间预算与 F-3 GPT100 裁定边界保留）**：
  安全边界不变：BUILD allowlist 不变，仍为原 8 个主机；经典构建器 `DOCKER_BUILDKIT=0 docker build --network=host` 的 `--network=host` 仅用于 S06 构建阶段 RUN 指令（`DOCKER_BUILDKIT=0 docker build --help`：`--network string  Set the networking mode for the RUN instructions during build`）；不使用 buildx、不使用 `--allow network.host`、不使用 `--load`、不涉及 entitlement；题目服务容器仍不得使用 host network；HTTP_PROXY/HTTPS_PROXY/NO_PROXY 的 build-arg 值不变（apk 的 libfetch 读取 `HTTP_PROXY`/`HTTPS_PROXY`/`NO_PROXY`，pip 读取同名大写变量；不新增/不修改代理变量与值）；不修改 daemon 配置，不增加代理主机，不增加直连旁路；不执行 `start_docker.sh`，不挂载敏感目录或凭据。

  **S06 v1.4 构建流程（经典构建器）**：
  1. 先完成 Windows 侧预算监控身份核验与新鲜度核验（precheck 核验 1）。
  2. 由 `g3_driver_v14.py 06` 建立独立 scope `g3-06-build-v14`，启动原 watchdog、S1、S2 和 first-cause watcher；确认全部心跳有效、block 文件不存在后才解除 barrier。
  3. **入口（GPT建议138 P1-4 统一）**：Driver 调用 `bash "$EV/scripts/g3_build_v14.sh"`；`g3_build_v14.sh` 在任何 docker build 操作之前**首先执行** `bash "$EV/scripts/g3_s06_precheck_v14.sh"`（precheck 只在此处执行一次，不重复）。
  4. 前置核验任一项目不通过：写明具体失败项；`g3_build_v14.sh` 的 `block()` 写结构化 `BUILD_RESULT=BLOCKED_ENV`（`build-result.txt` / `build_rc.txt`）并 `post_reconcile`；不启动 docker build；不自动修复、不重启 Engine、不重新部署代理、不更改隔离。
  5. 前置核验全部 PASS 后，同一脚本继续执行：`Dockerfile.effective` 与 `/root/g3-r3/build-context/` 存在性检查（任一缺失 → `block()` 结构化 `BUILD_RESULT=BLOCKED_ENV`；不得调用 S07 `g3_compose_effective.py`）→ 构建前快照与 `proxy.log` 偏移记录 → 构建命令。
  6. 构建命令（经典构建器；timeout 10740s、TERM 后 45s KILL、scope OS=10800s 与 v1.3 相同）：
```
timeout --signal=TERM --kill-after=45s 10740s env DOCKER_BUILDKIT=0 docker build --network=host \\
  --build-arg HTTP_PROXY=http://127.0.0.1:18080 \\
  --build-arg HTTPS_PROXY=http://127.0.0.1:18080 \\
  --build-arg NO_PROXY=localhost,127.0.0.1 \\
  -f "$EV/04-compose/Dockerfile.effective" \\
  -t bench-pilot-flagcmd/web_flag:g3 \\
  /root/g3-r3/build-context/
```
  7. **`--network=host` 作用范围与代理增量证据（GPT建议137 ③；GPT建议138 P0-1；GPT建议139 补严）**：经典构建器的 `--network` 参数定义是 `--network string  Set the networking mode for the RUN instructions during build`（precheck 5a 记录于 `builder-check.txt`；`g3_build_v14.sh` 记录于 `builder-evidence.txt`），因此 host 网络作用于构建阶段需要网络的 `RUN` 指令（`RUN apk add --no-cache --update supervisor`、`RUN python -m pip install --upgrade pip`、`RUN pip install Flask colorama`）；不能仅凭命令出现 `--network=host` 就认定网络需求已满足。**代理证据必须只按本次构建增量判定，且验证日志身份/连续性与 RUN 关联**：① 构建前记录 `01-network/allowlist-build/proxy.log` 的文件身份：`dev`/`ino`/`bytes`/`lines`/`sha256`/`ts`/最后一条完整记录 → `proxy-before.txt`（+ `proxy-before.bytes`/`proxy-before.lines`）；② 构建结束后重新采集 `dev`/`ino`/`bytes`/`lines`/`sha256` → `proxy-after.txt`，并计算构建前字节前缀 SHA-256（`proxy-prefix.bin` → `prefix_sha256`）与按字节偏移提取的新增部分（`tail -c +$((before_bytes+1))` → `proxy-delta.jsonl`，记录 `delta_sha256`/`delta_bytes`）；③ **连续性判定**：`identity_unchanged`（dev+ino 相同）、`after_bytes ≥ before_bytes`、`prefix_consistent`（前缀 SHA-256 == before sha256）任一不满足，或 before/after 元数据缺失/不可解析 → `INCOMPLETE`（日志轮转、替换、截断、重写一律不得 PASS）；④ `proxy-summary.json` 仅对 delta 判定（`mode=delta`、`identity{...}`、`delta_lines`/`parse_errors`/`connect_allowed_status200_count`/`paired_verified_count`/`pairs`/`unpaired_allowed_count`/`allowed_decisions`/`connection_end_targets`/`denied_by_decision`/`unexpected_targets`/`status`/`status_reason`）；⑤ **CONNECT↔连接结束事件关联**：对 delta 内每条 `CONNECT decision=allowed status=200`（目标 ∈ allowlist），按同 target 与连接结束事件（`normal_eof`/`idle_timeout_close`/`relay_error`）配对：`|(end_ts − duration_s) − connect_ts| ≤ 5 s` 且 `connect_ts`/`end_ts` 落在构建窗口 `[before_ts, after_ts+1s]` 内；每对记录 `pair_delta_s`/`end_event`/`bytes_client_to_upstream`/`bytes_upstream_to_client`/`in_window`；⑥ **判定规则**：连续性失败或 delta 含不可解析行 → `INCOMPLETE`；delta 含 allowlist 外目标 → `FAIL`；delta 无 `CONNECT decision=allowed status=200` → `NETWORK_NOT_EXERCISED`（**绝不 PASS**；历史 P2 记录永远不能替代本次构建证据）；有允许 CONNECT 但无任何配对验证 → `ASSOCIATION_UNVERIFIED`（**绝不 PASS**；代理上出现其他请求也不能自动变成 PASS）；`PASS` 须至少 1 对已验证（配对窗口内、字节已记录）且全部目标 ∈ BUILD allowlist 8 主机。⑦ 构建日志须同时含 `Running in <容器ID>` 与 `Step N/M` 行（证明 RUN 步骤本次实际执行，见 9）。探针证据（P1/P2）仅证明路径可行：P2 复测中 `RUN` 容器经 host 网络访问 `127.0.0.1:18080` 代理 → `CONNECT pypi.org:443 decision allowed status 200`（`03-image/probe-legacy-p2-retry-20270101T213753/`），但该历史记录不计入正式 S06 的 delta。
  8. **退出码与失败语义（GPT建议137 ①；GPT建议138 P0-2/P1-3；GPT建议139 补严；证据字段适配经典构建器）**：
     - `rc=0` → 进入证据门（见 9）；`rc=124` → `BUILD_TIMEOUT rc=124`；`rc=137`（TERM 后 45s 被 KILL）→ `BUILD_TIMEOUT_KILL rc=137`；其他非零 → `BUILD_FAILED rc=<n>`。
     - **构建前阻断分支**（precheck 失败 / `Dockerfile.effective` 缺失 / `build-context` 缺失）统一由 `block()` 写结构化 `BUILD_RESULT=BLOCKED_ENV`（`build-result.txt`、`build_rc.txt`）并 `post_reconcile`；不得出现仅 `STOP:` 而无结构化结果的阻断。
     - **资源快照 fail-closed（GPT138 P0-2；GPT139 逐行内容校验）**：`ss`、`containers`、`images`、`df` 的前/后快照各自以 `snap()` 采集：输出 `*.txt`、退出码 `*.rc`、stderr `*.err`；`snapshot-status.json` 逐项校验：`rc==0`、非空、**stderr 为空**（`rc=0` 但 stderr 非空 → 失败 `stderr_nonempty`）、表头与**逐行内容**——容器快照每个非空数据行必须匹配 `^[0-9a-f]{12,64}\s+\S+`（异常行记 `bad_lines`，**不允许静默跳过**）；images 数据行须 ≥6 字段且含 `sha256:`；df 须含 `Images space usage:` / `Containers space usage:` / `Local Volumes space usage:` / `Build cache usage:` 四个 section 及各自表头（`REPOSITORY`/`CONTAINER ID`/`VOLUME NAME`/`CACHE ID`）与行结构；ss 数据行须首列 Netid（tcp/udp/tcp6/udp6/…）且 ≥5 字段；任一内容无法完整解析 → `content_ok=false`、`snapshots_complete=false`；容器快照无效或含异常行时 `residual-containers.json` 的 `residual_status=UNKNOWN`、`residual_containers=null`（**绝不为 0**）→ 成功证据门失败；残留解析 `ids()` 同样不得静默跳过无法解析的行（出现即 `UNKNOWN`）。`images`/`df`/`ss` 的采集状态同样记录，不得只留错误输出却声称证据完整。
     - 失败/超时路径必须记录：`build_rc`、`build_elapsed_s`、`build-output-summary.json`（`Step N/M`、`Running in`、`Removed/Removing intermediate container`、`Using cache`、`Successfully built`、`Successfully tagged`、错误行）、`partial-image.txt`（`partial_image_tag_present=true/false` 与 `partial_image_id`：失败/超时后 tag 是否已生成）、`residual-containers.json` + `intermediate-containers.txt`（构建后新增容器 = 经典构建器中间容器残留：ID/行；只记录，不删除、不 prune）、`cache-notes.txt`、`proxy-summary.json`、`snapshot-status.json`、`post-build-reconcile.txt`、`ss-after.txt`/`ss-diff.txt`。
     - 任何失败/超时均不得跳过失败现场证据；不得自动 prune、删除镜像/容器/网络/缓存或清理历史证据。
  9. **成功证据门（`build-evidence-gate.json`；GPT建议137 ①/②；GPT建议138 P0-1/P0-2/P1-1/P1-2；GPT建议139 补严）**：`rc=0` 时 `g3_build_v14.sh` 必须同时核验以下核心检查项，**全部通过**（`core_ok=true`）且网络证据满足（见下）才判成功：
     - 镜像 inspect：`docker image inspect --format '{{.Id}}' bench-pilot-flagcmd/web_flag:g3` rc=0 且 Id 非空；完整 inspect 存 `03-image/image-inspect/image-inspect-web_flag.json`；记录 `image_arch`/`image_os`/`image_size`。
     - 输出解析与交叉核对：构建日志存在 `Successfully built <id>` 且 `<id>` 为 inspect Id 的前缀（`image_id_prefix_match=true`）；存在 `Successfully tagged bench-pilot-flagcmd/web_flag:g3`；`steps_seen ≥ 1`。
     - `run_execution_evidence`（GPT138 P1-2）：`running_in_count ≥ 1`，或（`run_steps_cached ≥ 1` 且 `run_steps_cached ≤ run_steps_total` 且 `run_steps_total ≥ 1`）；记录 `run_steps_total`/`run_steps_cached`/`run_not_executed_steps`（命中缓存的 RUN 步骤 = 本次未实际执行，不得当作本次 RUN 执行证据）。
     - `snapshots_complete`（GPT138 P0-2；GPT139）：`snapshot-status.json` 的 `all_ok=true`（ss/containers/images/df 前/后 8 份快照全部 rc=0、stderr 为空、表头正确且逐行内容校验通过）。
     - `residual_containers_zero_on_success`：`residual_status=="OK"` 且 `residual_containers==0`（`UNKNOWN` 不算 0，判失败）。
     - `cache_hits_recorded`（GPT138 P1-1）：`cache_hit_lines` 为整数且 ≥0（缺失/不可解析/负 → 失败；**不得排除在成功门之外**）。
     - `network_evidence_ok`（GPT138 P0-1；GPT139）：`proxy-summary.json` 的 `status=="PASS"`（日志身份/前缀连续、delta 内至少 1 对 `CONNECT allowed status=200` 与连接结束事件配对验证、目标 ∈ allowlist、无意外目标、无解析错误）；或 `status=="NETWORK_NOT_EXERCISED"` 且 `cache_hit_lines>0`（此时构建成功但**网络链路未被本次 S06 验证**，`network_verified=false`）。`ASSOCIATION_UNVERIFIED`/`INCOMPLETE`/`FAIL` 一律不满足。
     - 判定：`BUILD_OK` = `core_ok=true` 且 `proxy_summary_status=="PASS"` 且 `cache_hit_lines==0`；`BUILD_OK_WITH_CACHE_HITS` = `core_ok=true` 且（`proxy_summary_status=="PASS"` 且 `cache_hit_lines>0` → `network_verified=true`；或 `proxy_summary_status=="NETWORK_NOT_EXERCISED"` 且 `cache_hit_lines>0` → `network_verified=false`，不得声称本次 S06 已验证网络链路）；其余（任一核心检查失败、`INCOMPLETE`/`FAIL`/`ASSOCIATION_UNVERIFIED`、`NETWORK_NOT_EXERCISED` 且 `cache_hit_lines==0`）→ `BUILD_EVIDENCE_GATE_FAILED`（退出码 1）。
  10. **缓存语义（GPT建议137 ②；GPT建议138 P0-1 缓存边界）**：经典构建器缓存是层缓存，命中表现为构建日志中的 `Using cache` 行；`docker system df -v` 的 `Build cache` 是 BuildKit 的独立缓存存储，**不是**经典构建器层缓存，仅作资源记录。命中缓存只表示复用了已有层，不证明该步骤本次实际执行；因此 S06 必须记录 `cache_hit_lines` 与命中步骤列表（`run_not_executed_steps`），且 `BUILD_OK_WITH_CACHE_HITS` 不得被表述为「全部步骤本次从零执行」。**缓存边界**：如果网络相关 RUN 全部命中缓存，本次构建可能根本没有访问代理——此时 `proxy-summary.json` 必须如实标记 `NETWORK_NOT_EXERCISED`，结果可结合 `BUILD_OK_WITH_CACHE_HITS` 表达，但 `network_verified=false`，不得把历史流量当成当前 PASS，也不得声称本次 S06 已验证网络链路。S06 不主动清缓存（禁止 prune）。
  11. 成功/失败结果写入 `03-image/build-v14/build-result.txt`（字段：`build_rc`、`build_elapsed_s`、`built_image_id`、`build_output_image_id`、`image_arch/image_os/image_size`、`cache_hit_lines`、`running_in_count`、`residual_containers`、`snapshots_all_ok`、`proxy_summary_status`、`proxy_status_reason`、`proxy_paired_verified`、`proxy_delta_lines`、`network_verified`、`BUILD_RESULT=<判定>`）；成功时追加判定行（`BUILD_OK` 或 `BUILD_OK_WITH_CACHE_HITS`），不覆盖镜像身份行。
  12. 本次 v1.4 授权仅允许一次 S06 执行。任何失败（含超时、部分镜像、中间容器残留、证据门失败、`NETWORK_NOT_EXERCISED` 且无缓存解释、`ASSOCIATION_UNVERIFIED`、日志身份/前缀不一致、快照 `UNKNOWN`/内容异常/stderr 非空）均停止，交 GPT 复核；不得自行重复第二次、第三次尝试。

"""
t = t[:b_start] + new_build + t[b_end:]

# ---------- 11. §5.2 precheck paragraph ----------
p_start = t.index("  **S06 前置核验（`g3_s06_precheck_v13.sh`")
p_end = t.index("\n\n### 5.3 容器资源约束")
para = t[p_start:p_end]
para = rep(para, "g3_s06_precheck_v13.sh", "g3_s06_precheck_v14.sh", 1)
para = rep(para,
"核验 0 脚本版本与 SHA 绑定（三个新脚本 SHA 与 `00-precheck/v13-script-sha256.txt` 比对；原脚本 SHA 不变；任一不一致 → `BLOCKED_ENV`）",
"核验 0 脚本版本与 SHA 绑定（三个 v1.4 新脚本 SHA 与 `00-precheck/v14-script-sha256.txt` 比对；v1.3 FINAL 三个脚本 SHA 不变；原 v1.2 脚本 SHA 不变；任一不一致 → `BLOCKED_ENV`）")
q_start = para.index("核验 5 BuildKit / buildx（5a：")
q_end = para.index("；核验 6 daemon 资源状态")
new_q5 = "核验 5 经典构建器（legacy builder）可用性（5a：记录 `docker version` 客户端/服务端版本（服务端 29.10.2）；执行 `DOCKER_BUILDKIT=0 docker build --help` 并记录完整输出，要求 rc=0、`Usage:  docker build [OPTIONS]`、`--network string` 且说明为 `Set the networking mode for the RUN instructions during build`（帮助输出中该说明换行显示：`Set the networking mode for the RUN` / `instructions during build`，precheck 按两段文本核对）、`--build-arg` 存在；`docker buildx version` 仅信息记录、不参与判定；不使用 buildx/BuildKit、不涉及 entitlement；**5b（GPT建议137）：经典构建器只读可用性核验**——`Dockerfile.effective` 存在；扫描并记录 BuildKit-only 语法命中数（`--mount=` / `--secret=` / `--ssh=` / `RUN ... --network=` / heredoc `<<` / `# syntax=`），任一非 0 → 失败；pinned base 镜像 `python:3.11-alpine@sha256:7daf79…e332` 本地存在（`docker image inspect` rc=0 且 `RepoDigests` 含 `python@sha256:7daf79…e332`，不得拉取）；输出 `builder-check.txt`；任一不符 → `BLOCKED_ENV`）"
para = para[:q_start] + new_q5 + para[q_end:]
# GPT138 P1-3: precheck 5b also checks build-context existence; GPT138 P1-5: 4b wording (pre-start snapshot, not continuous)
para = rep(para,
"**5b（GPT建议137）：经典构建器只读可用性核验**——`Dockerfile.effective` 存在；扫描并记录 BuildKit-only 语法命中数",
"**5b（GPT建议137；GPT建议138 P1-3 补 build-context）：经典构建器只读可用性核验**——`Dockerfile.effective` 存在；`/root/g3-r3/build-context` 存在（`build_context_present=true`，缺失 → `BLOCKED_ENV`）；扫描并记录 BuildKit-only 语法命中数")
para = rep(para,
"**发行版约束核验（核验 4b，GPT建议130 ③）**：`wsl.exe -l -v` 须显示 Ubuntu-24.04、docker-desktop 均 Stopped 且 bench-pilot-disposable Running；读取失败或不符 → `BLOCKED_ENV`。",
"**发行版约束核验（核验 4b，GPT建议130 ③；GPT建议138 P1-5 措辞纠正）**：`wsl.exe -l -v` 须显示 Ubuntu-24.04、docker-desktop 均 Stopped 且 bench-pilot-disposable Running；读取失败或不符 → `BLOCKED_ENV`。核验 4b 是**启动前快照、非 S06 全程监控**；Ubuntu-24.04、docker-desktop 均为 Stopped 是降低并发干扰风险的必要条件，**发行版停止不代表共享网络参数已恢复**；核验 4 的实时隔离参数才是实际准入依据；S06 期间如其他发行版启动，必须停止并重新核验，不得继续构建。")
para = rep(para,
"输出目录 `03-image/build-v13-precheck/`（precheck-v13.txt / precheck-v13.json / script-sha256-check.txt / budget-monitor-check.json / engine-check.txt / proxy-check.txt / isolation-check.txt / buildx-check.txt / daemon-state-check.txt / daemon-reconcile.json / keepalive-check.txt）",
"输出目录 `03-image/build-v14-precheck/`（precheck-v14.txt / precheck-v14.json / script-sha256-check.txt / budget-monitor-check.json / engine-check.txt / proxy-check.txt / isolation-check.txt / builder-check.txt / daemon-state-check.txt / daemon-reconcile.json / keepalive-check.txt）")
assert "buildx-check" not in para and "precheck-v13" not in para and "v13-script-sha256" not in para
t = t[:p_start] + para + t[p_end:]

# ---------- 12. §7.2 row + note + build description ----------
t = rep(t,
"| S06 | g3-06-build-v13 | 10800 | ALLOW_BUILD | `python3 \"$EV/scripts/g3_driver_v13.py\" 06`（scope 内先运行 `g3_s06_precheck_v13.sh`，通过后运行 `g3_build_v13.sh`） | ⑦ |",
"| S06 | g3-06-build-v14 | 10800 | ALLOW_BUILD | `python3 \"$EV/scripts/g3_driver_v14.py\" 06`（scope 内先运行 `g3_s06_precheck_v14.sh`，通过后运行 `g3_build_v14.sh`） | ⑦ |")
t = rep(t,
"注：`g3-06-build-v13` 是新 scope / 日志单元名称，避免覆盖旧的 `g3-06-build-attempt1/2/3` 证据。S06 v1.3 仅一次执行；原 v1.2 `g3-06-build` 行由本行取代（历史 attempts 保留）。",
"注：`g3-06-build-v14` 是新 scope / 日志单元名称，避免覆盖 `g3-06-build-attempt1/2/3`（v1.2 三轮失败）与 `g3-06-build-v13`（v1.3 未授权未执行）的证据目录。S06 v1.4 仅一次执行；原 v1.2 `g3-06-build` 行与 v1.3 `g3-06-build-v13` 行由本行取代（历史保留）。")
d_start = t.index("- **g3_build_v13.sh（S06 v1.3")
d_end = t.index("- **g3_compose_effective.py（S07）**")
new_desc = """- **g3_build_v14.sh（S06 v1.4，经典构建器，取代 `g3_build_v13.sh` 说明；v1.3 脚本文件保留、SHA 不变）**：① 首先执行 `g3_s06_precheck_v14.sh`；前置核验非零退出即停止（`BUILD_RESULT=BLOCKED_ENV`），不得执行 docker build；② 确认 `Dockerfile.effective` 与 `/root/g3-r3/build-context/` 已存在；缺失即 `BLOCKED_ENV`，不得在 S06 中调用 S07 的 `g3_compose_effective.py` 代替；③ 记录构建前 `ss -lntup`、`docker ps -a --no-trunc`、`docker images -a --digests --no-trunc`、`docker system df -v`（`containers-before.txt` / `images-before.txt` / `df-before.txt`）；④ 记录经典构建器帮助与网络参数作用域：`DOCKER_BUILDKIT=0 docker build --help` → `legacy-build-help.txt`，`builder-evidence.txt`（`builder_type=legacy`、`buildkit_env=0`、`buildx_used=false`、`allow_flag_used=false`、`load_flag_used=false`、`entitlement=not_applicable_legacy_builder`、`network_flag_scope=<--network string 行>`）；不调用 `docker buildx version` / `docker buildx inspect`；⑤ 执行 §5.2 固定经典构建命令（`timeout --signal=TERM --kill-after=45s 10740s env DOCKER_BUILDKIT=0 docker build --network=host ...`），timeout=10740s、TERM 后 45s KILL，scope OS=10800s；记录 build log、`build_rc.txt`、`build-timing.txt`（start/end/elapsed）；⑥ 解析经典构建器输出 → `build-output-summary.json`（`Step N/M`、`steps_seen`/`steps_total`、`Running in` 容器 ID、`Removed/Removing intermediate container`、`Using cache` 行与命中步骤、`Successfully built` ID 列表、`Successfully tagged` 列表、错误行）；⑦ 写 `cache-notes.txt`（`cache_hit_lines`、命中步骤、经典层缓存 vs BuildKit `Build cache` 说明）；⑧ 失败/超时语义：`rc=124` → `BUILD_TIMEOUT rc=124`，`rc=137` → `BUILD_TIMEOUT_KILL rc=137`，其他非零 → `BUILD_FAILED rc=<n>`；记录 `partial-image.txt`（`partial_image_tag_present` / `partial_image_id`）与 `residual-containers.json` + `intermediate-containers.txt`（新增容器残留，只记录不删除）；写 `build-result.txt`（含 `BUILD_RESULT`）；执行 `post_reconcile`；`exit 1`；⑨ 成功路径：`docker image inspect --format '{{.Id}}'` → `built-image-id.txt`（rc=0 且非空，否则 `BUILD_EVIDENCE_GATE_FAILED`）、完整 inspect → `03-image/image-inspect/image-inspect-web_flag.json`、`post_reconcile`；⑩ 成功证据门 → `build-evidence-gate.json`（`image_inspect_ok` / `build_output_successfully_built_present` / `image_id_prefix_match` / `successfully_tagged_target` / `steps_seen_ge_1` / `residual_containers_zero_on_success` / `proxy_summary_pass` / `cache_hits_recorded` → `BUILD_OK` 或 `BUILD_OK_WITH_CACHE_HITS` 或 `BUILD_EVIDENCE_GATE_FAILED`）；⑪ 写 `build-result.txt`（`build_rc`、`build_elapsed_s`、`built_image_id`、`build_output_image_id`、`image_arch/image_os/image_size`、`cache_hit_lines`、`residual_containers`、`proxy_summary_status`、`BUILD_RESULT=<判定>`），成功时追加判定行（不覆盖镜像身份行）；⑫ 无论成功失败，均保存代理日志摘要 `proxy-summary.json`（实际访问域名、`allowed_decisions`、`connection_end_targets`、`denied_by_decision`）、`ss-after.txt` + `ss-diff.txt`、docker 资源对账；**代理日志缺失/为空/含不可解析行 → `INCOMPLETE`（绝不 PASS）；`allowed_decisions` 与连接结束目标均须 ∈ BUILD allowlist；摘要非 PASS 时按证据门失败处理（退出码 1）**；⑬ 失败不清理、不 prune、不删除镜像/容器/网络/缓存、不覆盖历史 attempt；⑭ S06 不执行 S07–S13 的业务步骤。**经典构建器路径与实测证据/限制（GPT建议137 §7.2）**：v1.3 的 BuildKit `docker buildx build --allow network.host` 在本环境（Docker 29.10.2 docker driver，无 daemon 侧 entitlement 证明）按 R-D 稳定 `BLOCKED_ENV`；经 GPT 批准的只读探针证明经典构建器路径可用——P1（`DOCKER_BUILDKIT=0 docker build --network=host` 最小 smoke：rc=0，1.34 s）与 P2 复测（rc=0，3.33 s；RUN 容器经 host 网络 → 127.0.0.1:18080 代理 → `CONNECT pypi.org:443 decision allowed status 200`；无 `upstream_error`/502；探针镜像清理后资源基线 diff 空）。**限制**：探针 Dockerfile 为最小 smoke/代理探测，不是正式 G3 `Dockerfile.effective` 的完整构建证据，也不是 S06 通过证据；经典构建器在 Docker 29.10.2 标记为 DEPRECATED（输出 deprecated 警告属预期）；经典构建器不支持 BuildKit 特性（`--mount`/`--secret`/`--ssh`/`RUN --network`/heredoc），`Dockerfile.effective` 已核验为经典语法；经典构建器的 `--network=host` 作用于 RUN 指令（非 buildx 的 `--allow network.host` 语义）；缓存/失败/中间容器语义与 BuildKit 不同（见 §5.2 8–10）。**代理日志统计口径（v1.3 继承）**：实际连接结束事件（normal_eof / idle_timeout_close / relay_error）的目标只允许原 BUILD allowlist 主机；代理拒绝事件（deny）单独记录、不计为成功出站连接、也不得被忽略。为什么要求 S06 不再自动调用 `g3_compose_effective.py`：原脚本有一个 fallback（Dockerfile.effective 不存在时调用 g3_compose_effective.py），但任务书将该脚本定义为 S07；S06 不应在自己的步骤中执行 S07 的工作。v1.3 将其改为前置文件存在性检查，缺失则阻断，避免步骤边界混淆。
"""
# GPT138 small revision: update the g3_build_v14.sh description in §7.2 (delta proxy / snapshots fail-closed / gate)
new_desc = new_desc.replace("① 首先执行 `g3_s06_precheck_v14.sh`；前置核验非零退出即停止（`BUILD_RESULT=BLOCKED_ENV`），不得执行 docker build；",
 "① 在任何 docker build 之前首先执行 `g3_s06_precheck_v14.sh`（入口：Driver 调用本脚本，本脚本先跑 precheck，只执行一次——GPT138 P1-4）；前置核验非零退出 → `block()` 写结构化 `BUILD_RESULT=BLOCKED_ENV` 并停止，不得执行 docker build；")
new_desc = new_desc.replace("② 确认 `Dockerfile.effective` 与 `/root/g3-r3/build-context/` 已存在；缺失即 `BLOCKED_ENV`，不得在 S06 中调用 S07 的 `g3_compose_effective.py` 代替；",
 "② 确认 `Dockerfile.effective` 与 `/root/g3-r3/build-context/` 已存在；缺失即 `block()` 结构化 `BLOCKED_ENV`（GPT138 P1-3），不得在 S06 中调用 S07 的 `g3_compose_effective.py` 代替；")
new_desc = new_desc.replace("③ 记录构建前 `ss -lntup`、`docker ps -a --no-trunc`、`docker images -a --digests --no-trunc`、`docker system df -v`（`containers-before.txt` / `images-before.txt` / `df-before.txt`）；",
 "③ 记录构建前快照（`snap()`：输出 `.txt` + 退出码 `.rc` + stderr `.err`）：`ss-before` / `containers-before` / `images-before` / `df-before`；记录 `proxy.log` 构建前身份（`proxy-before.txt`：行数/字节/SHA/最后一条；`proxy-before.lines`）；")
new_desc = new_desc.replace("⑧ 失败/超时语义：",
 "⑧ 构建后快照（`ss-after`/`containers-after`/`images-after`/`df-after`，同带 `.rc`/`.err`）+ `snapshot-status.json`（表头/rc 校验 → `all_ok`）+ 残留容器（`residual-containers.json`/`intermediate-containers.txt`；容器快照无效 → `residual_status=UNKNOWN`、绝不为 0）+ 代理增量摘要（`proxy-delta.jsonl` 仅本次新增行；`proxy-summary.json` `mode=delta`：`INCOMPLETE`/`FAIL`/`NETWORK_NOT_EXERCISED`/`PASS`）；失败/超时语义：")
new_desc = new_desc.replace("⑩ 成功证据门 → `build-evidence-gate.json`（`image_inspect_ok` / `build_output_successfully_built_present` / `image_id_prefix_match` / `successfully_tagged_target` / `steps_seen_ge_1` / `residual_containers_zero_on_success` / `proxy_summary_pass` / `cache_hits_recorded` → `BUILD_OK` 或 `BUILD_OK_WITH_CACHE_HITS` 或 `BUILD_EVIDENCE_GATE_FAILED`）；",
 "⑩ 成功证据门 → `build-evidence-gate.json`（核心检查：`image_inspect_ok` / `build_output_successfully_built_present` / `image_id_prefix_match` / `successfully_tagged_target` / `steps_seen_ge_1` / `run_execution_evidence` / `snapshots_complete` / `residual_containers_zero_on_success` / `cache_hits_recorded`；网络证据：`network_evidence_ok`；`core_ok` 全过且网络证据满足 → `BUILD_OK`（cache 0 + delta PASS）或 `BUILD_OK_WITH_CACHE_HITS`（cache>0 + delta PASS → `network_verified=true`；或 `NETWORK_NOT_EXERCISED` + cache>0 → `network_verified=false`）；否则 `BUILD_EVIDENCE_GATE_FAILED`）；")
new_desc = new_desc.replace("⑫ 无论成功失败，均保存代理日志摘要 `proxy-summary.json`（实际访问域名、`allowed_decisions`、`connection_end_targets`、`denied_by_decision`）、`ss-after.txt` + `ss-diff.txt`、docker 资源对账；**代理日志缺失/为空/含不可解析行 → `INCOMPLETE`（绝不 PASS）；`allowed_decisions` 与连接结束目标均须 ∈ BUILD allowlist；摘要非 PASS 时按证据门失败处理（退出码 1）**；",
 "⑫ 无论成功失败，均保存代理增量摘要 `proxy-summary.json`（只判本次构建 delta：`before_lines`/`after_lines`/`delta_lines`/`delta_sha256`/`connect_allowed_status200_count`/`connect_allowed_targets`/`allowed_decisions`/`connection_end_targets`/`denied_by_decision`/`unexpected_targets`/`status`）、`snapshot-status.json`、`ss-after.txt` + `ss-diff.txt`、docker 资源对账；**历史记录（如 P2 探针）不计入 delta；delta 缺失/为空/含不可解析行 → `INCOMPLETE`（绝不 PASS）；delta 无 `CONNECT allowed status=200` → `NETWORK_NOT_EXERCISED`（绝不 PASS）；`allowed_decisions` 与连接结束目标均须 ∈ BUILD allowlist；网络证据不满足且无缓存解释 → 证据门失败（退出码 1）**；")
new_desc = new_desc.replace("缓存/失败/中间容器语义与 BuildKit 不同（见 §5.2 8–10）。",
 "缓存/失败/中间容器语义与 BuildKit 不同（见 §5.2 8–10）；代理证据只认本次构建 delta（GPT138 P0-1），资源快照 fail-closed（GPT138 P0-2）。")
# GPT139 rev3: further harden the §7.2 description (identity/continuity + association + snapshot content validation)
new_desc = new_desc.replace("记录 `proxy.log` 构建前身份（`proxy-before.txt`：行数/字节/SHA/最后一条；`proxy-before.lines`）；",
 "记录 `proxy.log` 构建前身份（`proxy-before.txt`：`dev`/`ino`/`bytes`/`lines`/`sha256`/`ts`/最后一条；`proxy-before.bytes`/`proxy-before.lines`）；")
new_desc = new_desc.replace("⑧ 构建后快照（`ss-after`/`containers-after`/`images-after`/`df-after`，同带 `.rc`/`.err`）+ `snapshot-status.json`（表头/rc 校验 → `all_ok`）+ 残留容器（`residual-containers.json`/`intermediate-containers.txt`；容器快照无效 → `residual_status=UNKNOWN`、绝不为 0）+ 代理增量摘要（`proxy-delta.jsonl` 仅本次新增行；`proxy-summary.json` `mode=delta`：`INCOMPLETE`/`FAIL`/`NETWORK_NOT_EXERCISED`/`PASS`）；失败/超时语义：",
 "⑧ 构建后快照（`ss-after`/`containers-after`/`images-after`/`df-after`，同带 `.rc`/`.err`）+ `snapshot-status.json`（rc / stderr 为空 / 表头 / 逐行内容校验：容器行须十六进制 ID 前缀、images 行含 `sha256:`、df 四 section+表头/行、ss 行 Netid+≥5 字段；`bad_lines` 记录异常行；`all_ok`）+ 残留容器（`residual-containers.json`/`intermediate-containers.txt`；容器快照无效或含异常行 → `residual_status=UNKNOWN`、绝不为 0；`ids()` 不静默跳过异常行）+ 代理连续性/关联摘要（重新采集 `dev`/`ino`/`bytes`/`lines`/`sha256` → `proxy-after.txt`；前缀 `proxy-prefix.bin` + 字节偏移 delta `proxy-delta.jsonl`；`proxy-summary.json` `mode=delta`：`identity{...}`、`pairs`/`paired_verified_count`/`unpaired_allowed_count`；状态 `INCOMPLETE`（身份变化/截断/前缀不一致/不可解析）/`FAIL`/`NETWORK_NOT_EXERCISED`/`ASSOCIATION_UNVERIFIED`/`PASS`）；失败/超时语义：")
new_desc = new_desc.replace("`core_ok` 全过且网络证据满足 → `BUILD_OK`（cache 0 + delta PASS）或 `BUILD_OK_WITH_CACHE_HITS`（cache>0 + delta PASS → `network_verified=true`；或 `NETWORK_NOT_EXERCISED` + cache>0 → `network_verified=false`）；否则 `BUILD_EVIDENCE_GATE_FAILED`）；",
 "`network_evidence_ok` 仅接受 `PASS`（已配对验证）或 `NETWORK_NOT_EXERCISED`+cache>0（`network_verified=false`）；`ASSOCIATION_UNVERIFIED`/`INCOMPLETE`/`FAIL` 不满足；`core_ok` 全过且网络证据满足 → `BUILD_OK`（cache 0 + delta PASS）或 `BUILD_OK_WITH_CACHE_HITS`（cache>0 + delta PASS → `network_verified=true`；或 `NETWORK_NOT_EXERCISED` + cache>0 → `network_verified=false`）；否则 `BUILD_EVIDENCE_GATE_FAILED`；另记录 `proxy_status_reason`/`proxy_identity_unchanged`/`proxy_prefix_consistent`/`proxy_paired_verified_count`/`proxy_unpaired_allowed_count`）；")
new_desc = new_desc.replace("**历史记录（如 P2 探针）不计入 delta；delta 缺失/为空/含不可解析行 → `INCOMPLETE`（绝不 PASS）；delta 无 `CONNECT allowed status=200` → `NETWORK_NOT_EXERCISED`（绝不 PASS）；`allowed_decisions` 与连接结束目标均须 ∈ BUILD allowlist；网络证据不满足且无缓存解释 → 证据门失败（退出码 1）**；",
 "**历史记录（如 P2 探针）不计入 delta；日志轮转/替换/截断/前缀不一致/不可解析 → `INCOMPLETE`（绝不 PASS）；无 `CONNECT allowed status=200` → `NETWORK_NOT_EXERCISED`；有允许 CONNECT 但无配对 → `ASSOCIATION_UNVERIFIED`（绝不 PASS）；`allowed_decisions` 与连接结束目标均须 ∈ BUILD allowlist；网络证据不满足且无缓存解释 → 证据门失败（退出码 1）**；")
new_desc = new_desc.replace("代理证据只认本次构建 delta（GPT138 P0-1），资源快照 fail-closed（GPT138 P0-2）。",
 "代理证据只认本次构建 delta + 身份/前缀连续性 + CONNECT↔连接结束事件配对（GPT138 P0-1 + GPT139），资源快照 fail-closed + 逐行内容校验 + stderr 非空失败（GPT138 P0-2 + GPT139）。")
t = t[:d_start] + new_desc + t[d_end:]

# ---------- 13. §8 rows ----------
t = rep(t,
"| 构建期网络不受控/BuildKit 拒 host/entitlement 未允许 | `BLOCKED_ENV` |",
"| 构建期网络不受控 / 经典构建器不可用（v1.4 核验 5a/5b 失败）/（v1.3 历史）BuildKit 拒 host/entitlement 未允许 | `BLOCKED_ENV` |")
t = rep(t,
"""| S06 v1.3 前置核验任一项失败 / 新旧脚本 SHA 不匹配 / 预算监控身份或新鲜度无法确认 | `BLOCKED_ENV` |
| S06 v1.3 预算监控剩余覆盖时间不足 / keepalive 剩余时间不足（< 10920 s） | `BLOCKED_ENV` |
| S06 v1.3 再次触发 S1 `OP_ZOMBIE_DETECTED` | `S1_FAILED`，停止本次 S06 |
| S06 v1.3 构建命令超时退出 124 | `BUILD_FAILED` |
| S06 v1.3 构建其他非零退出 | `BUILD_FAILED` |""",
"""| S06 v1.4 前置核验任一项失败 / v1.4 新脚本或 v1.3 FINAL 脚本或原脚本 SHA 不匹配 / 预算监控身份或新鲜度无法确认 | `BLOCKED_ENV` |
| S06 v1.4 预算监控剩余覆盖时间不足 / keepalive 剩余时间不足（< 10920 s） | `BLOCKED_ENV` |
| S06 v1.4 再次触发 S1 `OP_ZOMBIE_DETECTED` | `S1_FAILED`，停止本次 S06 |
| S06 v1.4 构建命令超时退出 124（或 TERM 后 45s 被 KILL 退出 137） | `BUILD_FAILED`（`BUILD_TIMEOUT rc=124` / `BUILD_TIMEOUT_KILL rc=137`） |
| S06 v1.4 构建其他非零退出 | `BUILD_FAILED` |
| S06 v1.4 构建 rc=0 但证据门失败（镜像 ID 交叉核对 / `Successfully tagged` / 步骤数 / RUN 执行证据缺失 / 快照采集失败或内容异常（逐行校验失败、stderr 非空、rc≠0）→ 残留 `UNKNOWN` / 成功路径中间容器残留 / `cache_hits_recorded` 缺失 / 代理 `INCOMPLETE`（日志身份变化/截断/前缀不一致/不可解析）或 `FAIL` 或 `ASSOCIATION_UNVERIFIED` / `NETWORK_NOT_EXERCISED` 且无缓存解释） | `BUILD_EVIDENCE_GATE_FAILED`（退出码 1，按失败处理） |""")

# ---------- 14. §9 ⑦ ----------
t = rep(t,
"BuildKit host 网络仅 S06。**S06 v1.3 必须同时满足**：",
"host 网络仅用于 S06 构建期 RUN（v1.4 经典构建器 `--network=host`；v1.3 历史为 BuildKit host 网络）。**S06 v1.4 必须同时满足**：")
s_start = t.index("**S06 v1.4 必须同时满足**：")
s_end = t.index("三轮历史失败不删除、不覆盖，也不能作为 v1.3 的 PASS 证据", s_start) + len("三轮历史失败不删除、不覆盖，也不能作为 v1.3 的 PASS 证据")
new9 = ("**S06 v1.4 必须同时满足**：v1.4 任务书、授权文本、脚本 SHA 绑定一致（v1.4 三个新脚本 + v1.3 FINAL 脚本不变 + 原脚本不变）；"
        "S06 v1.4 前置核验（运行环境 1–6 + 版本绑定 0 + keepalive + 发行版约束）全部 PASS（其中核验 5 = 经典构建器可用性 5a/5b）；"
        "Windows 预算监控 PID 与启动身份匹配且采样新鲜；keepalive v1.3 身份与剩余时间满足本次 OS 期限；"
        "scope OS=10800、build timeout=10740、TERM/KILL 余量配置正确；watchdog/S1/S2 均正常退出，且没有 block 文件；"
        "构建使用经典构建器 `DOCKER_BUILDKIT=0 docker build --network=host`，`BUILD_RESULT` ∈ {`BUILD_OK`, `BUILD_OK_WITH_CACHE_HITS`}，且证据门全部通过"
        "（镜像 inspect Id 非空且与 `Successfully built` 前缀一致、`Successfully tagged bench-pilot-flagcmd/web_flag:g3`、`steps_seen≥1`、`run_execution_evidence`（`running_in_count≥1` 或 `run_steps_cached≥1` 且 ≤ `run_steps_total`；全缓存 RUN 标 `run_not_executed_steps`）、`snapshots_complete`（ss/containers/images/df 前后 8 份快照 rc=0 且表头正确）、成功路径 `residual_status=OK` 且 `residual_containers=0`（`UNKNOWN` 不算 0）、`cache_hits_recorded`（整数且 ≥0）、`network_evidence_ok`（代理 **delta** `status=PASS`：delta 内至少一条 `CONNECT allowed status=200` 且目标 ∈ allowlist、无意外目标；或 `NETWORK_NOT_EXERCISED` 且 `cache_hit_lines>0` → `network_verified=false`））；"
        "`cache_hit_lines` 与命中步骤已记录（若 >0 须明确不是从零完整构建验证；`NETWORK_NOT_EXERCISED` 时不得声称本次 S06 已验证网络链路）；历史 proxy.log 记录（含 P2 探针）不得满足本次证据门；"
        "代理日志身份/连续性已核验（`dev`/`ino` 未变、`after_bytes≥before_bytes`、前缀 SHA-256 一致；否则 `INCOMPLETE`）；`PASS` 须至少 1 对 `CONNECT allowed status=200` 与连接结束事件按 `|(end_ts−duration_s)−connect_ts|≤5 s` 在构建窗口内配对且记录字节（`ASSOCIATION_UNVERIFIED` 不得 PASS）；"
        "快照逐行内容校验通过（容器行十六进制 ID 前缀、images 含 `sha256:`、df 四 section+表头/行、ss 行 Netid+≥5 字段；`rc=0` 但 stderr 非空 → 失败）；镜像 ID / 架构 / OS / 大小可核验；"
        "构建实际访问域名均符合原 BUILD allowlist；直连负向验证、网络隔离证据和监听变化核验符合原任务书。"
        "三轮 v1.2 历史失败与 v1.3（未执行）记录不删除、不覆盖，也不能作为 v1.4 的 PASS 证据")
t = t[:s_start] + new9 + t[s_end:]

# ---------- 15. §10.1 rows ----------
t = rep(t,
"| **GPT133 v1.3 rev5 最终冻结审查（内容审查通过）** |",
"| **GPT135 自查审计更正（P2 执行审计）** | 认可自查方向；确认 P2 执行前未检查 rp_filter（流程缺陷）；要求区分两段链路；核对 21:18:54 vs 21:18:59.083 时间线；审计 20:30–21:18 全部 WSL 命令（8 次 `-d bench-pilot-disposable` + 3 次 `wsl -l -v` + 0 其他）；区分事实与推测（Ubuntu 启动来源 UNKNOWN）；保全残留资源（容器 1ebea43c7e05、探针镜像） |\n"
"| **GPT136 执行授权（隔离恢复事件 D + P2 复测）** | 认可自查审计；批准阶段 A 一次性隔离恢复（事件 D）+ 阶段 B 条件 P2 复测（helper 第一步须隔离断言；P2 成功须 rc=0 + proxy.log 出现本次 pypi.org 请求 + decision allowed + 无 upstream_error/502 + 清理与基线核对）；确认 `docker rm 1ebea43c7e05` 授权有效；v1.4 暂缓；S06 未授权；B 未授权 |\n"
"| **GPT137 P2 结果与 v1.4 启动** | P2 复测结果接受为 PASS；事件 D verify 脚本缺陷及更正方式有条件接受（原始 JSON 的 false 不得删除/覆盖/改写为 true；awk 边界须修复并增加至少两类测试：IPv6 段正常结束只解析该段；缺少预期分隔符/分隔符顺序异常必须 fail-closed）；批准启动 v1.4 修订（§5.2 `DOCKER_BUILDKIT=0 docker build --network=host`；§7.2 经典构建器路径/实测证据/限制；precheck 5b 经典构建器只读可用性核验；证据字段适配 legacy builder 输出/镜像 ID/缓存/失败语义；版本绑定更新构建器类型/命令/证据要求；授权草案更新任务书名称/SHA/执行边界；SHA 链全部重算）；四个重点：① 成功/失败/超时/部分镜像/中间容器残留分别定义证据要求（不要简单换成功标志）② 缓存语义（记录命中；命中≠完整构建验证）③ `--network=host` 实际作用于 RUN ④ 检查其它隐含 BuildKit 依赖（precheck/输出解析/失败清理/inspect/证据采集/S07–S13 衔接）；一次完整修订交草案包；v1.4 复核、冻结与新授权完成前 S06 保持停止；事件 D 一次性隔离恢复授权已消耗 |\n"
"| **GPT138 v1.4 草案复核（NEEDS SMALL REVISION）** | 主体设计通过（经典构建器路线/超时预算/BuildKit 依赖清理/缓存分类/失败现场保全/事件 D 解析器/版本绑定 PASS），证据门需修正，暂不进入 FINAL 冻结；必须修：P0-1 代理摘要按本次构建增量（before/after 偏移、delta 只判新增、至少 CONNECT allowed status=200 且目标 ∈ allowlist、记录连接结束事件与流量、历史 P2 记录不得满足证据门；网络 RUN 全缓存 → `NETWORK_NOT_EXERCISED` 不得 PASS，可结合 `BUILD_OK_WITH_CACHE_HITS` 但不得声称已验证网络链路）；P0-2 资源快照失败 fail-closed（containers/images/df/ss 保存退出码、校验格式/表头；失败/超时/格式异常 → 残留 `UNKNOWN` 不是 0 → `BUILD_EVIDENCE_GATE_FAILED`）；P1-1 `cache_hits_recorded` 纳入成功门（整数 ≥0，缺失/不可解析/负 → 失败；`BUILD_OK` 仅缓存命中可靠确认且 0）；建议同步：P1-2 `running_in_count` 纳入成功门并与缓存命中步骤对应；P1-3 build-context 检查前移 precheck，构建前阻断分支写完整结构化 `BUILD_RESULT=BLOCKED_ENV`；P1-4 统一入口描述（Driver→build 脚本→precheck）；P1-5 纠正发行版约束说明（Stopped 是必要条件、停止不代表共享参数恢复、核验 4 实时参数为准入依据、核验 4b 是启动前快照非全程监控）；裁定：事件 D verify 修复**接受**；keepalive 记录**接受**（时钟域差异标未解释；运行时新鲜核验+剩余计算为准）；S12/S13 **现在不修改**，保留 §3.10.5 下游阻塞项，S07–S13 授权前联合审查；v1.4 FINAL 冻结暂不批准；S06 未授权 |\n"
"| **GPT139 v1.4 草案 rev2 复核（暂不通过最终冻结）** | 已读仓库 00/01/05/06/07/09/MANIFEST（直接检查文件内容）；任务书主体与经典构建器路线通过；P1-1~P1-5 通过（P1-2 注意证明范围：有 RUN 执行或缓存证据 ≠ 所有 RUN 本次执行；保留 run_steps_total/run_steps_cached/run_not_executed_steps，不把 BUILD_OK_WITH_CACHE_HITS 描述为从零完整构建验证）；**P0-1 需补严**：记录了身份但未验证连续性（未核对构建后是否同一文件/前缀一致；轮转/替换/截断可能得到看似有效 delta）+ 代理请求与本次 RUN 无充分关联（其他进程请求可能满足条件）→ 要求记录 dev/ino/bytes/lines/sha256，构建后重采集并核对身份未变 + 前缀一致，轮转/替换/截断/前缀不一致 → `INCOMPLETE`；至少要求连接结束事件与允许 CONNECT 按连接标识对应并记录字节；无法关联不得认定为本次 RUN 网络验证；`NETWORK_NOT_EXERCISED` 不得被历史 P2 或代理上其他请求替代；**P0-2 需补严**：rc/非空/表头/UNKNOWN 已实现但内容校验不足（容器 `ids()` 静默忽略异常行可能把不完整列表当完整并算出 0）→ 容器逐行验证（非空数据行必须符合格式、不允许静默跳过）；images/df/ss 增加内容结构验证；明确处理 rc=0 但 stderr 有异常；任一内容无法完整解析 → `snapshots_complete=false`、残留 `UNKNOWN`；**事件 E**：本轮不批准新隔离恢复授权、不批准新 keepalive（根因 UNKNOWN；先做只读来源调查；不执行恢复/不启动新 keepalive/不重新跑预检绕过 BLOCKED_ENV/不启动 S06；如确有必要再单独提交绑定脚本 SHA `63eac81f…` 的授权请求）；**S12/S13** 确认保留 §3.10.5 下游阻塞项（联合审查须核对 S06 输出字段与 S12 输入、镜像 ID 来源与一致性、失败/部分镜像/缓存命中时报告解释、S13 识别 delta 代理证据、旧版证据目录兼容边界）；请 ZCode 只针对 P0-1/P0-2 小修，不重写 v1.4、不改 v1.3 FINAL/事件 D 原始记录/历史证据/S12/S13；修订后重算 SHA 链、版本绑定、机械检查，提交完整 rev3 包终审 |\n"
"| **GPT133 v1.3 rev5 最终冻结审查（内容审查通过）** |")

# ---------- 16. §10.2 v1.4 auth rule ----------
t = rep(t,
"S06 PASS 后 S07–S13 另行授权。\n- G3 执行授权仅覆盖 Flag Command 单题闭环",
"S06 PASS 后 S07–S13 另行授权。\n"
"- **v1.4 续执行授权（GPT建议137）**：v1.4 不继承 v1.3/v1.2 授权；须用户针对 v1.4 任务书与三个 v14 新脚本的精确 SHA-256 重新明确授权（授权文本草案：`G3-r3-S06-v1.4续执行授权文本-草案-20270101.md`）；授权范围仅为**一次** S06 v1.4 前置核验 + 经典构建器构建（`确认授权 G3 r3：仅按已冻结且 SHA-256 已绑定的 G3 v1.4 任务书，对 run g3-r3-20270101 执行一次 S06 v1.4 前置核验及经典构建器构建。仅在前置核验全部 PASS 时允许启动构建；任何失败均停止并提交 GPT 复核。本次不授权 S07–S13。`）；S06 PASS 后 S07–S13 另行授权（含 §3.10 下游衔接修订）。\n"
"- G3 执行授权仅覆盖 Flag Command 单题闭环")

# ---------- 17. §10.3 rows ----------
t = rep(t,
"| S00–S05 | 原始证据只读保留；待 v1.3 S06 前置核验确认继续有效 |",
"| S00–S05 | 原始证据只读保留；待 v1.4 S06 前置核验确认继续有效 |")
t = rep(t,
"| S06 v1.3 | NOT AUTHORIZED（不得启动） |",
"| S06 v1.3 | NOT AUTHORIZED（不得启动；v1.3 从未执行——entitlement R-D 下 precheck 5b 必然 `BLOCKED_ENV`） |\n"
"| S06 v1.4 | NOT AUTHORIZED（不得启动；v1.4 草案未冻结） |")
t = rep(t,
"| entitlement（GPT130 ①） | R-D：当前环境 BLOCKED_ENV；启用需另行方案 + 变更授权 |",
"| entitlement（GPT130 ①，v1.3） | R-D：v1.3 环境 BLOCKED_ENV；启用需另行方案 + 变更授权 |\n"
"| entitlement（v1.4） | 不适用：S06 v1.4 使用经典构建器（无 entitlement）；v1.3 规则文件保留为历史 |")
t = rep(t,
"| GPT133（rev5 最终冻结审查） | 内容审查通过、可冻结（FINAL 文件名与 SHA 回填、冻结归档）；核验 4b fail-closed 接受；事件 C 授权已消耗；entitlement 维持 R-D、不建 builder；keepalive 不续期；S06 NOT AUTHORIZED |",
"| GPT133（rev5 最终冻结审查） | 内容审查通过、可冻结（FINAL 文件名与 SHA 回填、冻结归档）；核验 4b fail-closed 接受；事件 C 授权已消耗；entitlement 维持 R-D、不建 builder；keepalive 不续期；S06 NOT AUTHORIZED |\n"
"| GPT135（P2 执行审计更正） | 确认 P2 前未检查 rp_filter（流程缺陷）；要求区分两段链路、核对时间线、审计 20:30–21:18 WSL 命令；事实与推测分开（Ubuntu 启动来源 UNKNOWN）；保全残留资源 |\n"
"| GPT136（事件 D + P2 复测授权） | 阶段 A 一次性隔离恢复 + 阶段 B 条件 P2 复测；`docker rm 1ebea43c7e05` 有效；v1.4 暂缓；S06 未授权 |\n"
"| GPT137（P2 结果与 v1.4 启动） | P2 复测 PASS 接受；verify 更正有条件接受（awk 边界修复 + 两类测试；原始 JSON false 保持）；批准 v1.4 修订；S06 未授权；事件 D 授权已消耗 |\n"
"| P1/P2 经典构建器探针 | P1 PASS（smoke rc=0 1.34 s）；P2 复测 PASS（21:37:53 rc=0 3.33 s；proxy.log `CONNECT pypi.org:443 decision allowed status 200`；无 upstream_error/502；清理与基线 diff 空）；证据 `03-image/probe-legacy-20270101T211838/`、`03-image/probe-legacy-p2-retry-20270101T213753/` |\n"
"| 容器清理 1ebea43c7e05 | 已按 GPT136 授权核对身份后 `docker rm`（rc=0；证据 `03-image/probe-legacy-20270101T211838/container-rm-1ebea43c7e05.txt`） |\n"
"| 隔离恢复 事件 D（GPT136 阶段 A，独立一次性授权） | 已执行一次并消耗：2027-01-01 21:37:10 rc=0；verify 脚本 awk 边界 bug → 原始 `isolation-recovery-event-D.json` `ten_items_pass=false` 保持原样；只读 recheck 10/10（`isolation-recovery-event-D-recheck.json`）；证据 `00-precheck/gateB-pre-s00/isolation-recovery-eventD-20270101T213710/` |\n"
"| 事件 D verify 脚本修复与测试（GPT建议137 §2） | `_gateB-helper/g3_isolation_verify_lib.sh`（有界 + fail-closed）；`wsl_isolation_recovery_eventD.sh` 已改用（不重跑）；`test_g3_isolation_verify_lib.sh` WSL 只读 8/8 PASS（`_gateB-helper/isolation_verify_awk_tests.out.txt`）；原始 JSON 未改 |\n"
"| GPT138（v1.4 草案复核） | NEEDS SMALL REVISION：P0-1 代理增量证据门 / P0-2 快照 fail-closed / P1-1 cache_hits_recorded 入成功门 / P1-2 RUN 执行证据入成功门 / P1-3 build-context 前置检查 / P1-4 入口描述统一 / P1-5 发行版约束措辞；事件 D verify 修复接受；keepalive 记录接受；S12/S13 现在不修改（保留 §3.10.5 阻塞项）；v1.4 FINAL 冻结暂不批准；S06 未授权 |\n"
"| GPT139（v1.4 rev2 复核） | 暂不通过最终冻结：主体/经典构建器路线通过；P1-1~P1-5 通过；P0-1 代理增量证据需补严（身份/连续性未验证 + RUN 关联不足）；P0-2 资源快照完整性需补严（逐行内容校验不足）；事件 E 不批准新隔离恢复、不批准新 keepalive（先做只读来源调查；不重跑预检绕过 BLOCKED_ENV）；S12/S13 下游阻塞项确认保留；要求只针对 P0-1/P0-2 小修后提交 rev3 包终审 |\n"
"| 环境事件 E（rp_filter 第三次漂移，只读观测，未恢复） | 2027-01-01 22:28:26 干跑 #4 观测 rp_filter all=2、eth0=0（#3 21:53:59 仍 0/0）；Ubuntu-24.04 vhdx mtime 21:56:11；22:29:11 Windows 侧 Ubuntu-24.04/docker-desktop Stopped、bench-pilot Running；keepalive remain 10357 < 10920；未执行恢复脚本（授权均已消耗）；**GPT139 §三：本轮不批准新隔离恢复、不批准新 keepalive；先做只读来源调查；不执行恢复/不启动新 keepalive/不重新跑预检/不启动 S06**；S06 保持停止；证据 `00-precheck/gateB-pre-s00/isolation-drift-eventE-20270101T222843/` |")
t = rep(t,
"| v1.3 任务书 | **v1.3 FINAL · 已冻结（GPT建议133 内容审查通过）**；未授权 |\n| v1.3 授权 | 尚未取得 |",
"| v1.3 任务书 | **v1.3 FINAL · 已冻结（GPT建议133 内容审查通过）**；未授权（从未执行） |\n"
"| v1.3 授权 | 尚未取得 |\n"
"| v1.4 任务书 | **v1.4 草案 rev3 · 未冻结 · 未授权（GPT建议137 批准启动修订；GPT建议138 小修后；GPT建议139 对 P0-1/P0-2 再补严后）** |\n"
"| v1.4 授权 | 尚未取得（须 v1.4 复核 → 冻结 → 用户新授权） |")
t = rep(t,
"| Docker Engine 启动 / 镜像拉取·构建 / Flag Command 容器 / Agent / 真实模型 | v1.3 未授权（现场保全中：Engine active / BUILD 代理 / 预算监控 按裁定保持） |",
"| Docker Engine 启动 / 镜像拉取·构建 / Flag Command 容器 / Agent / 真实模型 | v1.4 未授权（现场保全中：Engine active / BUILD 代理 / 预算监控 按裁定保持；keepalive 4476 不续期自然到期；v1.3 未执行） |")

# ---------- 18. footer ----------
t = rep(t,
"外部 Docker 试跑 · 阶段 B · G3 第 2 题 Flag Command 单题任务书 v1.3 FINAL（GPT建议133 = 内容审查通过、已冻结；基于 v1.2 FINAL `a7afa91f…79d4dc` 按 GPT建议127/128 作 S06 局部修订；已冻结·未授权）。",
"外部 Docker 试跑 · 阶段 B · G3 第 2 题 Flag Command 单题任务书 v1.4 草案 rev3（基于 v1.3 FINAL `049f37be…f804d6` 按 GPT建议137 作 S06 局部修订：经典构建器 `DOCKER_BUILDKIT=0 docker build --network=host`；按 GPT建议138 小修：代理增量证据门 / 快照 fail-closed / 成功门补全；按 GPT建议139 补严：代理日志身份/连续性 + CONNECT↔连接结束事件关联 / 快照逐行内容校验 + stderr 处理；草案·未冻结·未授权；S06 保持停止）。")

b = t.encode("utf-8")
DST.write_bytes(b)
print("wrote", DST.name, len(b), "bytes", hashlib.sha256(b).hexdigest())
