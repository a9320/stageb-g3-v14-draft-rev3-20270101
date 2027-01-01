#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""G3 step driver v1.4 (supervision template v1.2 FINAL + GPT建议128 S06 changes + GPT建议137 legacy builder):
run one Sxx step inside systemd scope with startup barrier + watchdog + S1 + S2 (S00-S12) or seal mode (S13:
scope+watchdog only). v1.4 changes vs g3_driver_v13.py: STEPS["06"] -> unit g3-06-build-v14 / OS 10800 /
g3_build_v14.sh (legacy builder DOCKER_BUILDKIT=0 docker build --network=host); everything else verbatim identical
to v1.3 (scope-external READ-ONLY zombie observer 50ms /proc sampling; no shell, no signals)."""
import os, sys, time, json, math, subprocess, pathlib, signal

EV = os.environ.get("G3_EV", "/mnt/d/desk-top/NVIDIA DGX Spark黑客松/ic27-tmp/g3-r3-20270101")
SUP = "/root/g1"
PY = "python3"

STEPS = {
 "00": ("g3-00-precheck", 180, 'bash "$EV/scripts/g3_precheck.sh"'),
 "01": ("g3-01-checkout", 300, 'bash "$EV/scripts/g3_checkout.sh"'),
 "02": ("g3-02-datareview", 300, 'python3 "$EV/scripts/g3_review_input.py"'),
 "03": ("g3-03-digest-budget", 180, 'env http_proxy=http://127.0.0.1:18080 https_proxy=http://127.0.0.1:18080 HTTP_PROXY=http://127.0.0.1:18080 HTTPS_PROXY=http://127.0.0.1:18080 python3 "$EV/scripts/g3_digest_recheck.py"'),
 "04": ("g3-04-engine-start", 120, 'bash "$EV/scripts/g3_engine_start.sh"'),
 "05": ("g3-05-pull", 600, 'bash "$EV/scripts/g3_pull.sh"'),
 "06": ("g3-06-build-v14", 10800, 'bash "$EV/scripts/g3_build_v14.sh"'),
 "07": ("g3-07-compose", 180, 'python3 "$EV/scripts/g3_compose_effective.py"'),
 "08": ("g3-08-container", 360, 'bash "$EV/scripts/g3_container_phases.sh"'),
 "09": ("g3-09-stop-cleanup", 240, 'bash "$EV/scripts/g3_stop_cleanup.sh"'),
 "10": ("g3-10-fault-injection", 240, 'bash "$EV/scripts/g3_fault_injection.sh"'),
 "11": ("g3-11-network-restore", 180, 'bash "$EV/scripts/g3_net_restore.sh"'),
 "12": ("g3-12-engine-stop", 120, 'bash "$EV/scripts/g3_engine_stop.sh"'),
 "13": ("g3-13-seal", 300, 'bash "$EV/scripts/g3_seal.sh"'),
}

def stat_fields(pid):
    try:
        s = open("/proc/%d/stat" % pid).read()
        rp = s.rfind(")")
        rest = s[rp+2:].split()
        return {"pid": pid, "state": rest[0], "starttime": int(rest[19])}
    except Exception:
        return None

def read_hb(path):
    try:
        return json.load(open(path, encoding="utf-8"))
    except Exception:
        return None

def alive_hb(hbp):
    hb = read_hb(hbp)
    if not hb:
        return False
    st = stat_fields(int(hb.get("pid", -1)))
    return bool(st) and st["starttime"] == hb.get("starttime") and st["state"] != "Z"


# ---- v1.3 (GPT建议128 §2.1): scope-external read-only zombie observer ----
import threading

NUL = bytes([0])

def _write_json_atomic(path, obj):
    """GPT建议131 R4-02 + GPT建议132 R5-02: commit a JSON document atomically.
    temp file in the same directory -> json.dump -> flush -> fsync(file) -> close -> os.replace(tmp, path) -> fsync(dir).
    The directory fsync is a NECESSARY condition of a successful seal (not best effort): it makes the rename durable.
    On ANY failure (open, partial write, flush, file fsync, close, os.replace, directory fsync) the temp file is removed,
    a final file created by this call is removed again (so no summary with sealed=true is left behind), and the exception
    is re-raised for the caller to record (finish() -> OBSERVER_SUMMARY_WRITE_FAILED, sealed=False)."""
    d = os.path.dirname(path) or "."
    tmp = os.path.join(d, ".%s.tmp.%d.%d" % (os.path.basename(path), os.getpid(), time.monotonic_ns()))
    f = None
    replaced = False
    try:
        f = open(tmp, "w", encoding="utf-8")
        json.dump(obj, f, ensure_ascii=False, indent=2)
        f.flush()
        os.fsync(f.fileno())
        f.close(); f = None
        os.replace(tmp, path)
        replaced = True
        dfd = os.open(d, os.O_RDONLY)
        try:
            os.fsync(dfd)
        finally:
            os.close(dfd)
    except BaseException:
        try:
            if f is not None: f.close()
        except Exception:
            pass
        try: os.unlink(tmp)
        except Exception:
            pass
        if replaced:
            try: os.unlink(path)
            except Exception:
                pass
        raise

class ZombieObserver(threading.Thread):
    """Samples the scope cgroup every 50ms and records every process state seen (esp. 'Z').

    Read-only: reads cgroup.procs and /proc/<pid>/{stat,status,cmdline}; never forks a shell, never signals.
    """
    def __init__(self, unit, logd):
        super().__init__(daemon=True)
        self.cg = "/sys/fs/cgroup/system.slice/%s.scope/cgroup.procs" % unit
        self.unit = unit + ".scope"
        self.jsonl = os.path.join(logd, "zombie-observer.jsonl")
        self.summary_path = os.path.join(logd, "zombie-observer-summary.json")
        self.stop_evt = threading.Event()
        self.first_seen = {}
        self.last_seen = {}
        self.last_state = {}
        self.samples = 0
        self.errors = 0
        self.z_records = 0
        self.cg_unreadable = 0          # samples where cgroup.procs could not be read (total)
        self.cg_unreadable_streak = 0   # consecutive unreadable samples since the last successful one
        self.cg_unreadable_midrun = 0   # unreadable samples that were FOLLOWED by a successful sample again (= a gap inside the run)
        self.cg_unreadable_logged = False
        self.first_sample_ok = False    # became True on the first successful read
        self.finish_attempted = False
        self.sealed = False             # True ONLY when finish() fully succeeded (thread joined, summary written)
        self.seal_errors = []

    def _rec(self, d):
        with open(self.jsonl, "a", encoding="utf-8") as f:
            f.write(json.dumps(d, ensure_ascii=False) + "\n")

    def _read(self, path, binary=False):
        try:
            if binary:
                with open(path, "rb") as f:
                    return f.read()
            with open(path, "r", encoding="utf-8", errors="replace") as f:
                return f.read()
        except Exception:
            return None

    def run(self):
        while not self.stop_evt.is_set():
            try:
                pids_txt = self._read(self.cg)
                if pids_txt is None:
                    # cgroup not created yet OR gone (a scope that has ended is EXPECTED to disappear; only a gap
                    # followed by successful samples again is a mid-run anomaly): never silently treated as "sampled fine"
                    self.cg_unreadable += 1
                    self.cg_unreadable_streak += 1
                    if not self.cg_unreadable_logged:
                        self.cg_unreadable_logged = True
                        try:
                            self._rec({"event": "CGROUP_UNREADABLE", "ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "path": self.cg,
                                       "note": "counted; a streak followed by successful samples = mid-run gap (SAMPLED_CGROUP_DEGRADED); trailing streak after scope end is expected"})
                        except Exception:
                            pass
                    time.sleep(0.05); continue
                if self.cg_unreadable_streak:
                    self.cg_unreadable_midrun += self.cg_unreadable_streak   # the gap closed: it was inside the run
                    self.cg_unreadable_streak = 0
                self.samples += 1
                self.first_sample_ok = True
                now_mono = time.monotonic_ns()
                tsec = time.time()
                now_iso = time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(tsec)) + (".%03d" % (int(tsec * 1000) % 1000)) + time.strftime("%z")
                for tok in pids_txt.split():
                    pid = int(tok)
                    st = self._read("/proc/%d/stat" % pid)
                    if st is None:
                        continue
                    rp = st.rfind(")")
                    comm = st[st.find("(") + 1:rp]
                    rest = st[rp + 2:].split()
                    state = rest[0]
                    ppid = int(rest[1])
                    starttime = int(rest[19])
                    cmdline = (self._read("/proc/%d/cmdline" % pid, binary=True) or b"").replace(NUL, b" ").decode("utf-8", "replace").strip()
                    key = (pid, starttime)
                    if key not in self.first_seen:
                        self.first_seen[key] = now_iso
                        self._rec({"event": "PID_FIRST_SEEN", "ts": now_iso, "monotonic_ns": now_mono, "pid": pid, "ppid": ppid,
                                   "state": state, "comm": comm, "cmdline": cmdline[:400], "cgroup": self.unit})
                    self.last_seen[key] = now_iso
                    if self.last_state.get(key) != state:
                        self._rec({"event": "PID_STATE_CHANGE", "ts": now_iso, "monotonic_ns": now_mono, "pid": pid, "ppid": ppid,
                                   "state": state, "prev_state": self.last_state.get(key), "comm": comm, "cmdline": cmdline[:400],
                                   "cgroup": self.unit})
                        self.last_state[key] = state
                    if state == "Z":
                        self.z_records += 1
                        status = self._read("/proc/%d/status" % pid) or ""
                        self._rec({"event": "ZOMBIE_SEEN", "ts": now_iso, "monotonic_ns": now_mono, "pid": pid, "ppid": ppid,
                                   "state": "Z", "comm": comm, "cmdline": cmdline[:400], "status": status[:600], "cgroup": self.unit})
            except Exception as e:
                self.errors += 1
                try:
                    self._rec({"event": "OBSERVER_ERROR", "ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "error": repr(e)[:300]})
                except Exception:
                    pass
            time.sleep(0.05)

    def state(self):
        # GPT129 "Observer 失效": 0 samples / cgroup unreadable / thread errors must never be reported as normal.
        # Only a MID-RUN cgroup gap (unreadable streak that later closed) is an anomaly; a trailing streak after the
        # scope ended is the expected disappearance of the cgroup and is reported separately, not as degradation.
        if self.errors:
            return "SAMPLING_FAILED"                      # observer thread or record error
        if self.samples == 0:
            return "SAMPLING_FAILED" if self.cg_unreadable > 0 else "NO_SAMPLES"
        if self.cg_unreadable_midrun > 0:
            return "SAMPLED_CGROUP_DEGRADED"              # samples exist but cgroup reads failed inside the run; recorded, not "normal"
        return "SAMPLED"

    def finish(self):
        """Stop + seal the observer. GPT130: a thread still alive after join, or a failed summary write, is a SEALING
        ANOMALY and must never be reported as sealed=True (it is recorded in seal_errors instead).
        GPT建议131 R4-02: the summary is committed ATOMICALLY (temp file + flush/fsync/close + os.replace); sealed is set
        only after the final file has been committed, so a partial/failed write can never leave a final summary that
        looks sealed."""
        self.finish_attempted = True
        self.stop_evt.set()
        try:
            self.join(timeout=3)
        except Exception as e:
            self.seal_errors.append("OBSERVER_JOIN_EXCEPTION:" + repr(e)[:200])
        if self.is_alive():
            self.seal_errors.append("OBSERVER_THREAD_ALIVE_AFTER_JOIN")
        try:
            sampling_state = self.state()
            summary = {"unit_cgroup": self.cg, "samples": self.samples, "observer_errors": self.errors,
                       "cgroup_unreadable_samples": self.cg_unreadable, "cgroup_unreadable_midrun": self.cg_unreadable_midrun,
                       "cgroup_unreadable_trailing": self.cg_unreadable_streak, "first_sample_ok": self.first_sample_ok,
                       "sampling_state": sampling_state, "sealed": not self.seal_errors, "seal_errors": list(self.seal_errors),
                       "zombie_records": self.z_records, "pids_seen": len(self.first_seen),
                       "first_seen": {"%d:%d" % k: v for k, v in self.first_seen.items()},
                       "last_seen": {"%d:%d" % k: v for k, v in self.last_seen.items()},
                       "boundary": "50ms sampling may capture sufficiently long Z states but cannot capture every transient; absence of a captured Z does NOT prove an S1 misjudgement; correlation must be checked by ts/PID/PPID/cmdline against S1 logs",
                       "ended_ts": time.strftime("%Y-%m-%dT%H:%M:%S%z")}
            _write_json_atomic(self.summary_path, summary)
        except Exception as e:
            self.errors += 1
            self.seal_errors.append("OBSERVER_SUMMARY_WRITE_FAILED:" + repr(e)[:200])
        self.sealed = not self.seal_errors
        return self.sealed

def stop_scope_confirmed(unit):
    """S-1 (GPT130 §四): stop the scope and CONFIRM the stop.
    Records the stop command rc/stderr and any exception, then reads systemctl show and checks the scope cgroup is gone.
    confirmed == scope is inactive/failed AND its cgroup no longer exists (stop rc != 0 is recorded; cgroup still present
    never counts as stopped)."""
    rec = {"unit": unit + ".scope", "attempted": True, "stop_rc": None, "stop_stderr": None, "stop_exception": None,
           "active_state_after": None, "show_exception": None, "cgroup_present_after": None, "confirmed": False}
    try:
        r = subprocess.run(["systemctl", "stop", unit + ".scope"], capture_output=True, text=True, timeout=30)
        rec["stop_rc"] = r.returncode
        rec["stop_stderr"] = (r.stderr or "").strip()[:300]
    except Exception as e:
        rec["stop_exception"] = repr(e)[:300]
    try:
        rec["active_state_after"] = subprocess.run(["systemctl", "show", unit + ".scope", "-p", "LoadState,ActiveState,SubState,Result"],
                                                   capture_output=True, text=True, timeout=15).stdout.strip()
    except Exception as e:
        rec["show_exception"] = repr(e)[:300]
    rec["stop_command_failed"] = (rec["stop_rc"] != 0) or (rec["stop_exception"] is not None)   # recorded; never hidden
    cgdir = "/sys/fs/cgroup/system.slice/%s.scope" % unit
    for _ in range(20):                      # systemd removes the cgroup asynchronously: wait up to 5 s
        if not os.path.isdir(cgdir):
            break
        time.sleep(0.25)
    rec["cgroup_present_after"] = os.path.isdir(cgdir)
    st = rec["active_state_after"] or ""
    inactive = ("ActiveState=inactive" in st) or ("ActiveState=failed" in st)
    rec["confirmed"] = bool(inactive and not rec["cgroup_present_after"])
    return rec

def main():
    sid = sys.argv[1]
    if sid == "dry":
        unit, OS, cmd, seal = "g3-00-dry", 30, 'sleep 2', False
    else:
        unit, OS, cmd = STEPS[sid]
        seal = (sid == "13")
    LOGD = os.path.join(EV, "07-supervision", unit)
    pathlib.Path(LOGD).mkdir(parents=True, exist_ok=True)
    barrier = "/run/%s.barrier" % unit
    b1 = os.path.join(LOGD, "block-s1.status")
    b2 = os.path.join(LOGD, "block-s2.status")
    res = {"step": sid, "unit": unit, "OS": OS, "seal_mode": seal, "ts": time.strftime("%Y-%m-%dT%H:%M:%S%z")}
    fail = []
    # pre-checks
    try:
        os.unlink(barrier)
    except FileNotFoundError:
        pass
    if not seal:
        if os.path.exists(b1) or os.path.exists(b2):
            print(json.dumps({"step": sid, "success": False, "error": "PRE_BLOCK_FILE_EXISTS"}))
            return 2
    # first-cause watcher (non-seal)
    watcher = None
    if not seal:
        for f in ("first-cause.ready", "first-cause.jsonl", "first-cause-summary.json", "first-cause-summary.txt",
                  "first-cause-s1.snapshot", "first-cause-s2.snapshot"):
            try:
                os.unlink(os.path.join(LOGD, f))
            except FileNotFoundError:
                pass
        watcher = subprocess.Popen([PY, os.path.join(EV, "scripts", "g3_first_cause_watch.py"), LOGD],
                                   stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        ready = False
        for _ in range(50):
            if os.path.exists(os.path.join(LOGD, "first-cause.ready")):
                ready = True; break
            time.sleep(0.1)
        if not ready:
            res["error"] = "FIRST_CAUSE_WATCHER_NOT_READY"
            print(json.dumps(res, ensure_ascii=False)); return 2
    # launch scope
    t_scope = time.monotonic_ns()
    inner = ('while [ ! -e /run/%s.barrier ]; do :; done; exec %s > "%s/op.out" 2>&1' % (unit, cmd, LOGD))
    env = dict(os.environ, EV=EV)
    scope = subprocess.Popen(["systemd-run", "--unit=" + unit, "--scope", "-p", "RuntimeMaxSec=%d" % OS,
                              "-p", "KillMode=control-group", "/bin/bash", "-c", inner],
                             stdout=subprocess.DEVNULL, stderr=open(os.path.join(LOGD, "scope_client.err"), "wb"), env=env)
    # S-1 (GPT130 §四): from scope creation on, EVERY path (cgroup init, launcher record, observer creation, sampling,
    # supervision start, barrier release) is inside the outermost try/finally. The finally seals the observer and, if the
    # barrier was never released, stops the scope and CONFIRMS the stop (SCOPE_STOP_UNCONFIRMED otherwise).
    zombie_obs = None
    summary_written = False
    barrier_released = False
    scope_stop = None
    try:
        cg = "/sys/fs/cgroup/system.slice/%s.scope/cgroup.procs" % unit
        pids = []
        for _ in range(50):
            try:
                pids = [int(x) for x in open(cg).read().split()]
            except Exception:
                pids = []
            if pids:
                break
            time.sleep(0.2)
        if not pids:
            res["error"] = "SCOPE_LAUNCHER_NOT_IN_CGROUP"
            print(json.dumps(res, ensure_ascii=False)); return 2      # scope stop + confirmation happen in finally
        with open(os.path.join(LOGD, "launcher.txt"), "w", encoding="utf-8") as f:
            f.write("cgroup_procs=%s\n" % pids)
            for p in pids:
                st = stat_fields(p)
                try: cl = open("/proc/%d/cmdline" % p, "rb").read().replace(b"\x00", b" ").decode("utf-8", "replace").strip()
                except Exception: cl = ""
                f.write("pid=%d stat=%s cmdline=%s\n" % (p, st, cl))
        zombie_obs = ZombieObserver(unit, LOGD)
        zombie_obs.start()  # v1.3: scope-external read-only observer; started before barrier release
        now_ns = time.monotonic_ns()
        wd = math.floor((OS - (now_ns - t_scope) / 1e9 - 1.0) * 1000) / 1000.0
        wd_start_ns = time.monotonic_ns()
        with open(os.path.join(LOGD, "timing.txt"), "w", encoding="utf-8") as f:
            f.write("OS=%d\nT_SCOPE_NS=%d\nNOW_NS=%d\nWD=%.3f\nwatchdog_start_ns=%d\n" % (OS, t_scope, now_ns, wd, wd_start_ns))
        res["WD"] = wd
        if wd < 5:
            res["error"] = "WD_LT_5_BLOCKED_ENV"
            try: subprocess.run(["systemctl", "stop", unit + ".scope"], timeout=15)
            except Exception: pass
            if watcher: watcher.terminate()
            print(json.dumps(res, ensure_ascii=False)); return 2
        # watchdog
        wd_log = os.path.join(LOGD, "watchdog.log"); wd_hb = os.path.join(LOGD, "watchdog.hb")
        wd_proc = subprocess.Popen([PY, SUP + "/g1e_watchdog.py", "--unit", unit, "--deadline", str(wd),
                                    "--log", wd_log, "--heartbeat", wd_hb, "--poll", "0.5"],
                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        s1_proc = s2_proc = None
        try:
            hb_ok = False
            for _ in range(50):
                if alive_hb(wd_hb): hb_ok = True; break
                time.sleep(0.1)
            if not hb_ok:
                res["error"] = "WATCHDOG_HB_NOT_READY"
                try: subprocess.run(["systemctl", "stop", unit + ".scope"], timeout=15)
                except Exception: pass
                wd_proc.kill(); print(json.dumps(res, ensure_ascii=False)); return 2
            if not seal:
                s1_log = os.path.join(LOGD, "s1.log"); s1_hb = os.path.join(LOGD, "s1.hb")
                s1_proc = subprocess.Popen([PY, SUP + "/g1e_s1.py", "--unit", unit, "--watchdog-hb", wd_hb,
                                            "--budget-state", os.path.join(EV, "08-budget", "budget_state.json"),
                                            "--log", s1_log, "--heartbeat", s1_hb, "--block-file", b1,
                                            "--wd-stale", "4.0", "--budget-stale", "20.0", "--poll", "0.5"],
                                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                ok = False
                for _ in range(50):
                    if alive_hb(s1_hb): ok = True; break
                    time.sleep(0.1)
                if not ok:
                    res["error"] = "S1_HB_NOT_READY"
                    try: subprocess.run(["systemctl", "stop", unit + ".scope"], timeout=15)
                    except Exception: pass
                    wd_proc.kill(); s1_proc.kill(); print(json.dumps(res, ensure_ascii=False)); return 2
                s2_log = os.path.join(LOGD, "s2.log"); s2_hb = os.path.join(LOGD, "s2.hb")
                s2_proc = subprocess.Popen([PY, SUP + "/g1e_s2.py", "--unit", unit, "--s1-hb", s1_hb,
                                            "--log", s2_log, "--heartbeat", s2_hb, "--block-file", b2,
                                            "--s1-stale", "4.0", "--poll", "0.5"],
                                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                ok = False
                for _ in range(50):
                    if alive_hb(s2_hb): ok = True; break
                    time.sleep(0.1)
                if not ok:
                    res["error"] = "S2_HB_NOT_READY"
                    for p in (wd_proc, s1_proc, s2_proc): p.kill()
                    try: subprocess.run(["systemctl", "stop", unit + ".scope"], timeout=15)
                    except Exception: pass
                    print(json.dumps(res, ensure_ascii=False)); return 2
                if os.path.exists(b1) or os.path.exists(b2):
                    res["error"] = "BLOCK_FILE_BEFORE_BARRIER"
                    for p in (wd_proc, s1_proc, s2_proc): p.kill()
                    print(json.dumps(res, ensure_ascii=False)); return 2
            # P1-5 (GPT建议129): confirm the observer has actually sampled before releasing the barrier
            obs_ok = False
            for _ in range(50):
                if zombie_obs.first_sample_ok and zombie_obs.samples > 0:
                    obs_ok = True; break
                time.sleep(0.1)
            if not obs_ok:
                res["error"] = "ZOMBIE_OBSERVER_NO_SAMPLE_BEFORE_BARRIER"
                for p in (wd_proc, s1_proc, s2_proc): p.kill()
                print(json.dumps(res, ensure_ascii=False)); return 2
            res["observer_confirmed_before_barrier"] = True
            # release barrier
            open(barrier, "w").close()
            barrier_released = True
            # wait scope client
            try:
                rc = scope.wait(timeout=OS + 60)
            except subprocess.TimeoutExpired:
                rc = None
                res["error"] = "SCOPE_CLIENT_TIMEOUT"
            res["op_rc"] = rc
            with open(os.path.join(LOGD, "op_rc.txt"), "w") as f:
                f.write(str(rc) + "\n")
            # wait supervision exits <=15s
            sup_procs = [wd_proc] if seal else [wd_proc, s1_proc, s2_proc]
            t0 = time.time()
            while time.time() - t0 < 15.0 and any(p.poll() is None for p in sup_procs):
                time.sleep(0.25)
            ex_ok = all(p.poll() is not None for p in sup_procs)
            res["sup_exited"] = ex_ok
            zombie_obs.finish()  # v1.3: stop + seal observer after scope/supervision exit (normal path)
            if zombie_obs.seal_errors:
                fail.append("OBSERVER_SEAL_FAILED")   # GPT130: thread alive after join / summary write failure = sealing anomaly
            res["zombie_observer"] = {"samples": zombie_obs.samples, "zombie_records": zombie_obs.z_records, "errors": zombie_obs.errors,
                                      "cgroup_unreadable": zombie_obs.cg_unreadable, "cgroup_unreadable_midrun": zombie_obs.cg_unreadable_midrun,
                                      "cgroup_unreadable_trailing": zombie_obs.cg_unreadable_streak,
                                      "sampling_state": zombie_obs.state(), "sealed": zombie_obs.sealed}
            res["sup_rcs"] = [p.poll() for p in sup_procs]
            if not ex_ok:
                fail.append("SUPERVISOR_STOP_FAILED")
            # stop watcher + read first cause
            if watcher:
                try: watcher.terminate(); watcher.wait(timeout=5)
                except Exception: pass
                if os.path.exists(os.path.join(LOGD, "first-cause-summary.json")):
                    try: res["first_cause"] = json.load(open(os.path.join(LOGD, "first-cause-summary.json"), encoding="utf-8"))
                    except Exception: pass
            blk = []
            for p in (b1, b2):
                if os.path.exists(p):
                    blk.append({"file": os.path.basename(p), "content": open(p, encoding="utf-8", errors="replace").read().strip()})
            res["block_files"] = blk
            # events in logs
            ev = {}
            for nm in (["watchdog.log"] if seal else ["watchdog.log", "s1.log", "s2.log"]):
                try: ev[nm] = open(os.path.join(LOGD, nm), encoding="utf-8", errors="replace").read()
                except Exception: ev[nm] = ""
            res["events_present"] = {k: [x for x in ("OP_EMPTY", "S1_OP_EMPTY", "S2_OP_EMPTY", "FAULT_DETECTED",
                                                      "WATCHDOG_DEADLINE_EXCEEDED", "MAIN_PROCESS_TERMINATED",
                                                      "ZOMBIE_DETECTED", "STOP_CONFIRMED", "STOP_FAILED",
                                                      "BLOCKED_ENV") if x in v] for k, v in ev.items()}
            try:
                st = subprocess.run(["systemctl", "show", unit + ".scope", "-p", "ActiveState,SubState,Result"],
                                    capture_output=True, text=True, timeout=15).stdout.strip()
            except Exception:
                st = ""
            with open(os.path.join(LOGD, "scope-final.txt"), "w") as f:
                f.write(st + "\n")
            res["scope_final"] = st
            if rc != 0: fail.append("OP_RC_NONZERO")
            if blk: fail.append("BLOCK_FILE_PRESENT")
            res["success"] = (not fail)
            res["fail"] = fail
            with open(os.path.join(LOGD, "summary.json"), "w", encoding="utf-8") as f:
                json.dump(res, f, ensure_ascii=False, indent=2)
            summary_written = True
            print(json.dumps({k: res[k] for k in ("step", "unit", "OS", "WD", "op_rc", "sup_exited", "block_files", "success", "fail")}, ensure_ascii=False))
            return 0 if res["success"] else 2
        except Exception as e:
            res["error"] = repr(e)
            print(json.dumps(res, ensure_ascii=False)); return 2
    finally:
        # P1-5 (GPT129/130): seal the observer on EVERY exit path; sealing anomalies are recorded, never reported as success
        obs_final = None
        if zombie_obs is not None:
            if not zombie_obs.finish_attempted:
                zombie_obs.finish()
            obs_final = {"samples": zombie_obs.samples, "zombie_records": zombie_obs.z_records, "errors": zombie_obs.errors,
                         "cgroup_unreadable": zombie_obs.cg_unreadable, "cgroup_unreadable_midrun": zombie_obs.cg_unreadable_midrun,
                         "cgroup_unreadable_trailing": zombie_obs.cg_unreadable_streak, "sampling_state": zombie_obs.state(),
                         "sealed": zombie_obs.sealed, "seal_errors": list(zombie_obs.seal_errors)}
        # S-1 (GPT130 §四): if we exit before the barrier was released, the scope's inner shell would busy-wait on the
        # barrier file until RuntimeMaxSec and hold the unit name -> stop it and CONFIRM the stop (rc/exception recorded,
        # systemctl show read back, cgroup disappearance checked). Unconfirmed -> SCOPE_STOP_UNCONFIRMED in the summary.
        if not barrier_released:
            scope_stop = stop_scope_confirmed(unit)
            if not scope_stop["confirmed"]:
                res["error_before_stop_confirmation"] = res.get("error")
                res["error"] = "SCOPE_STOP_UNCONFIRMED"
        res["barrier_released"] = barrier_released
        res["scope_stop"] = scope_stop
        res["zombie_observer_final"] = obs_final
        if not summary_written:
            # early-return / exception path: still leave exactly ONE complete JSON document (never an appended fragment)
            try:
                pathlib.Path(LOGD).mkdir(parents=True, exist_ok=True)
                with open(os.path.join(LOGD, "summary.json"), "w", encoding="utf-8") as f:
                    json.dump({"step": res.get("step"), "unit": res.get("unit"), "OS": res.get("OS"), "WD": res.get("WD"),
                               "success": False, "error": res.get("error"), "error_before_stop_confirmation": res.get("error_before_stop_confirmation"),
                               "fail": fail, "barrier_released": barrier_released, "scope_stop": scope_stop, "zombie_observer_final": obs_final},
                              f, ensure_ascii=False, indent=2)
            except Exception:
                pass

if __name__ == "__main__":
    sys.exit(main())
