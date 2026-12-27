"""kube-play core: load questions, run setup / verify / reset / solution, store attempts.

Pure stdlib. Used by both the CLI (./kp) and the dashboard server.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field, asdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
QUESTIONS_DIR = ROOT / "questions"
EXAMS_DIR = ROOT / "exams"
COURSE_ROOT = ROOT / "course"
DATA_DIR = ROOT / "data"
ENGINE_DIR = ROOT / "engine"
ATTEMPTS_FILE = DATA_DIR / "attempts.jsonl"
EXAMS_FILE = DATA_DIR / "exams.jsonl"
SESSION_FILE = DATA_DIR / "session.json"
SAVED_FILE = DATA_DIR / "saved.json"

CLUSTER_NAME = os.environ.get("KP_CLUSTER", "ckad")
KCTX = os.environ.get("KCTX", f"kind-{CLUSTER_NAME}")
LABEL_KEY = "kube-play/question"


# --------------------------------------------------------------------------- questions

# CKAD exam domains: key -> (name, weight %). Order matters (display + derivation order).
DOMAINS: dict[str, tuple[str, int]] = {
    "design-build": ("Application Design and Build", 20),
    "deployment": ("Application Deployment", 20),
    "observability": ("Application Observability and Maintenance", 15),
    "config-security": ("Application Environment, Configuration and Security", 25),
    "networking": ("Services and Networking", 20),
}

_TOPIC_GROUPS = {
    "design-build": "jobs cronjobs pods containers images multi-container sidecars initcontainers storage pv-pvc "
                    "storageclass volumes scheduling daemonsets",
    "deployment": "deployments rollouts deployment-strategies helm kustomize",
    "observability": "probes logging troubleshooting debugging api-deprecations monitoring kubectl-output jsonpath events",
    "config-security": "configmaps secrets serviceaccounts security securitycontext rbac resources quotas limitranges "
                       "crds operators admission autoscaling",
    "networking": "services networking networkpolicy ingress dns",
}
# topic -> domain. Topics not listed (namespaces, labels, annotations, yaml-authoring) map to nothing.
TOPIC_DOMAIN: dict[str, str] = {t: d for d, ts in _TOPIC_GROUPS.items() for t in ts.split()}


def derive_domains(topics: list[str]) -> list[str]:
    found = {TOPIC_DOMAIN[t] for t in topics if t in TOPIC_DOMAIN}
    return [d for d in DOMAINS if d in found] or ["design-build"]


def domains_info() -> list[dict]:
    return [{"key": k, "name": n, "weight": w} for k, (n, w) in DOMAINS.items()]


@dataclass
class Question:
    id: str
    dir: Path
    title: str
    topics: list[str]
    difficulty: str
    weight: int
    namespaces: list[str]
    cleanup: list[str]
    source: str
    minutes: int
    sections: dict[str, str] = field(default_factory=dict)
    domains: list[str] = field(default_factory=list)
    mixed: bool = False

    @property
    def course_dir(self) -> Path:
        return COURSE_ROOT / self.id

    def render(self, text: str) -> str:
        return text.replace("{{COURSE}}", str(self.course_dir))

    @property
    def task(self) -> str:
        return self.render(self.sections.get("task", ""))

    @property
    def hints(self) -> list[str]:
        raw = self.render(self.sections.get("hints", ""))
        return [h[2:].strip() for h in re.split(r"\n(?=- )", "\n" + raw.strip()) if h.strip().startswith("- ")]

    @property
    def solution(self) -> str:
        return self.render(self.sections.get("solution", ""))

    def summary(self) -> dict:
        return {
            "id": self.id, "title": self.title, "topics": self.topics, "difficulty": self.difficulty,
            "weight": self.weight, "namespaces": self.namespaces, "minutes": self.minutes,
            "source": self.source,
            "domains": self.domains, "mixed": self.mixed,
        }


def _split_list(v: str) -> list[str]:
    return [x.strip() for x in v.split(",") if x.strip()]


def parse_question(qdir: Path) -> Question:
    text = (qdir / "question.md").read_text()
    m = re.match(r"^---\n(.*?)\n---\n(.*)$", text, re.S)
    if not m:
        raise ValueError(f"{qdir}: question.md needs a --- frontmatter block")
    meta: dict[str, str] = {}
    for line in m.group(1).splitlines():
        if ":" in line and not line.strip().startswith("#"):
            k, v = line.split(":", 1)
            meta[k.strip()] = v.strip()
    body = m.group(2)
    sections: dict[str, str] = {}
    for part in re.split(r"^## ", body, flags=re.M)[1:]:
        head, _, content = part.partition("\n")
        sections[head.strip().lower()] = content.strip()
    qid = meta.get("id") or qdir.name.split("-")[0]
    topics = _split_list(meta.get("topics", ""))
    doms = [d for d in _split_list(meta.get("domains", "")) if d in DOMAINS]
    doms = [d for d in DOMAINS if d in doms] or derive_domains(topics)
    return Question(
        id=qid, dir=qdir, title=meta.get("title", qdir.name),
        topics=topics,
        difficulty=meta.get("difficulty", "medium"),
        weight=int(meta.get("weight", "5")),
        namespaces=_split_list(meta.get("namespaces", "")),
        cleanup=_split_list(meta.get("cleanup", "")),
        source=meta.get("source", ""),
        minutes=int(meta.get("minutes", "6")),
        sections=sections,
        domains=doms, mixed=meta.get("mixed", "false").strip().lower() in ("true", "yes", "1"),
    )


def load_questions() -> dict[str, Question]:
    out: dict[str, Question] = {}
    for qdir in sorted(QUESTIONS_DIR.iterdir()):
        if qdir.is_dir() and (qdir / "question.md").exists():
            q = parse_question(qdir)
            out[q.id] = q
    return out


def resolve(qid: str, qs: dict[str, Question] | None = None) -> Question:
    qs = qs or load_questions()
    if qid in qs:
        return qs[qid]
    hits = [q for k, q in qs.items() if k.startswith(qid) or q.dir.name.startswith(qid)]
    if len(hits) == 1:
        return hits[0]
    if qid.isdigit():
        k = f"q{int(qid):02d}"
        if k in qs:
            return qs[k]
    raise KeyError(f"unknown question '{qid}'")


def load_exam_sets() -> dict[str, dict]:
    sets: dict[str, dict] = {}
    if EXAMS_DIR.exists():
        for f in sorted(EXAMS_DIR.glob("*.txt")):
            lines = [l.split("#")[0].strip() for l in f.read_text().splitlines()]
            title, minutes = f.stem, 120
            for l in f.read_text().splitlines():
                if l.startswith("# title:"):
                    title = l.split(":", 1)[1].strip()
                if l.startswith("# minutes:"):
                    minutes = int(l.split(":", 1)[1])
            sets[f.stem] = {"id": f.stem, "title": title, "minutes": minutes,
                            "questions": [l for l in lines if l]}
    return sets


# --------------------------------------------------------------------------- running scripts

def _env(q: Question) -> dict:
    env = dict(os.environ)
    env.update({
        "KCTX": KCTX, "COURSE_DIR": str(q.course_dir), "QID": q.id, "QDIR": str(q.dir),
        "KP_ROOT": str(ROOT), "PYTHONPATH": str(ENGINE_DIR), "LABEL_KEY": LABEL_KEY,
        "NAMESPACES": " ".join(q.namespaces),
    })
    return env


def _run(cmd: list[str], q: Question, log, timeout: int = 600) -> int:
    p = subprocess.Popen(cmd, cwd=q.dir, env=_env(q), stdout=subprocess.PIPE,
                         stderr=subprocess.STDOUT, text=True)
    timed_out = threading.Event()

    def _kill():  # watchdog: fires even if the script hangs without printing anything
        if p.poll() is None:
            timed_out.set()
            p.kill()

    timer = threading.Timer(timeout, _kill)
    timer.daemon = True
    timer.start()
    assert p.stdout
    try:
        for line in p.stdout:
            log(line.rstrip("\n"))
        rc = p.wait()
    finally:
        timer.cancel()
    if timed_out.is_set():
        log(f"!! {Path(cmd[-1]).name} killed after {timeout}s timeout")
        return 124
    return rc


def kubectl(*args: str, timeout: int = 60) -> subprocess.CompletedProcess:
    return subprocess.run(["kubectl", "--context", KCTX, *args], capture_output=True,
                          text=True, timeout=timeout)


def reset(q: Question, log=print) -> None:
    log(f"[reset] {q.id}: deleting namespaces / cluster resources / course files")
    if (q.dir / "reset.sh").exists():
        _run(["bash", str(q.dir / "reset.sh")], q, log)
    kubectl("delete", "ns", "-l", f"{LABEL_KEY}={q.id}", "--wait=false", "--ignore-not-found")
    for ns in q.namespaces:
        kubectl("delete", "ns", ns, "--wait=false", "--ignore-not-found")
    for res in q.cleanup:
        kubectl("delete", res, "--ignore-not-found", "--wait=false")
    kubectl("delete", "pv,storageclass,clusterrole,clusterrolebinding", "-l", f"{LABEL_KEY}={q.id}",
            "--ignore-not-found")
    # wait for namespaces to go away so a following setup does not race with termination
    deadline = time.time() + 180
    while time.time() < deadline:
        r = kubectl("get", "ns", *q.namespaces, "--ignore-not-found", "-o", "name") if q.namespaces else None
        if not r or not r.stdout.strip():
            break
        time.sleep(2)
    if q.course_dir.exists():
        shutil.rmtree(q.course_dir)
    _session_drop(q.id)


def setup(q: Question, log=print, do_reset: bool = True) -> bool:
    if do_reset:
        reset(q, log)
    q.course_dir.mkdir(parents=True, exist_ok=True)
    log(f"[setup] {q.id}: {q.title}")
    rc = _run(["bash", str(q.dir / "setup.sh")], q, log)
    if rc == 0:
        sess = _session()
        sess.setdefault("started", {})[q.id] = time.time()
        _session_save(sess)
        log(f"[setup] {q.id}: ready ✔")
    else:
        log(f"[setup] {q.id}: FAILED (exit {rc})")
    return rc == 0


def solve(q: Question, log=print) -> bool:
    log(f"[solution] {q.id}: applying reference solution")
    return _run(["bash", str(q.dir / "solution.sh")], q, log) == 0


def verify(q: Question, log=print, record: bool = True, mode: str = "practice",
           exam_id: str | None = None) -> dict:
    log(f"[verify] {q.id}: running checks")
    out_lines: list[str] = []

    def collect(line: str):
        out_lines.append(line)
        if not line.startswith("KP_RESULT "):
            log(line)

    rc = _run(["python3", str(q.dir / "verify.py")], q, collect, timeout=300)
    checks = []
    for line in out_lines:
        if line.startswith("KP_RESULT "):
            checks = json.loads(line[len("KP_RESULT "):])
    if not checks:
        checks = [{"name": "verifier ran", "passed": False, "weight": 1,
                   "detail": f"verify.py exited {rc} without results"}]
    total = sum(c.get("weight", 1) for c in checks)
    got = sum(c.get("weight", 1) for c in checks if c["passed"])
    sess = _session()
    started = sess.get("started", {}).get(q.id)
    result = {
        "ts": time.time(), "qid": q.id, "title": q.title, "topics": q.topics,
        "difficulty": q.difficulty, "score": got, "max": total,
        "pct": round(100 * got / total) if total else 0,
        "passed": got == total, "checks": checks, "mode": mode, "exam_id": exam_id,
        "hints_viewed": sess.get("hints", {}).get(q.id, 0),
        "solution_viewed": q.id in sess.get("solution", []),
        "elapsed_s": round(time.time() - started) if started else None,
    }
    for c in checks:
        log(("  ✔ " if c["passed"] else "  ✘ ") + c["name"] + (f"  — {c['detail']}" if c.get("detail") and not c["passed"] else ""))
    log(f"[verify] {q.id}: {got}/{total} ({result['pct']}%)")
    if record:
        DATA_DIR.mkdir(exist_ok=True)
        with ATTEMPTS_FILE.open("a") as f:
            f.write(json.dumps(result) + "\n")
    return result


def is_setup(q: Question) -> bool:
    if not q.namespaces:
        return q.course_dir.exists()
    r = kubectl("get", "ns", q.namespaces[0], "-o", "jsonpath={.status.phase}")
    return r.returncode == 0 and r.stdout.strip() == "Active"


def setup_flags(qs: dict[str, Question]) -> dict[str, bool]:
    """is_setup for every question with one kubectl call (one call per question is far too slow)."""
    r = kubectl("get", "ns", "-o", "json")
    active = {n["metadata"]["name"] for n in json.loads(r.stdout)["items"]
              if n["status"].get("phase") == "Active"} if r.returncode == 0 else set()
    return {q.id: (q.namespaces[0] in active) if q.namespaces else q.course_dir.exists() for q in qs.values()}


# --------------------------------------------------------------------------- cluster usage + clean up

def _question_namespaces(qs: dict[str, Question]) -> dict[str, str]:
    """{namespace: question id} for the question namespaces that exist now."""
    r = kubectl("get", "ns", "-o", "json")
    if r.returncode != 0:
        raise RuntimeError(r.stderr.strip()[:300] or "cannot list namespaces")
    declared = {ns: q.id for q in qs.values() for ns in q.namespaces}
    out = {}
    for n in json.loads(r.stdout)["items"]:
        name = n["metadata"]["name"]
        qid = declared.get(name) or n["metadata"].get("labels", {}).get(LABEL_KEY)
        if qid:
            out[name] = qid
    return out


def _mib(text: str) -> float:
    m = re.match(r"\s*([\d.]+)\s*([KMGT]?)i?B", text)
    return float(m.group(1)) * {"": 1 / 2**20, "K": 1 / 1024, "M": 1, "G": 1024, "T": 2**20}[m.group(2)] if m else 0.0


def usage() -> dict:
    """Pods and memory per question, plus memory per Docker container. Read only."""
    qs = load_questions()

    def node_stats(name: str) -> dict:
        try:   # an overloaded node can take minutes to answer: report "unknown" instead
            r = kubectl("get", "--raw", f"/api/v1/nodes/{name}/proxy/stats/summary", timeout=50)
            return json.loads(r.stdout) if r.returncode == 0 else {}
        except (subprocess.TimeoutExpired, ValueError):
            return {}

    def docker(*args: str) -> str:
        try:
            r = subprocess.run(["docker", *args], capture_output=True, text=True, timeout=50)
            return r.stdout if r.returncode == 0 else ""
        except (OSError, subprocess.TimeoutExpired):
            return ""

    with ThreadPoolExecutor(6) as ex:
        f_ns = ex.submit(_question_namespaces, qs)
        f_pods = ex.submit(kubectl, "get", "pods", "-A", "-o", "json")
        f_stats = ex.submit(docker, "stats", "--no-stream", "--format", "{{.Name}}\t{{.MemUsage}}")
        f_info = ex.submit(docker, "info", "--format", "{{.MemTotal}}")
        nodes = kubectl("get", "nodes", "-o", "name").stdout.split()
        summaries = list(ex.map(node_stats, [n.split("/", 1)[1] for n in nodes]))
        ns_of, pods_r = f_ns.result(), f_pods.result()
        stats_out, info = f_stats.result(), f_info.result().strip()
    mem: dict[str, float] = {}
    for d in summaries:
        for p in d.get("pods", []):
            ns = p["podRef"]["namespace"]
            mem[ns] = mem.get(ns, 0) + p.get("memory", {}).get("workingSetBytes", 0) / 2**20
    count: dict[str, int] = {}
    for p in json.loads(pods_r.stdout)["items"] if pods_r.returncode == 0 else []:
        if p["status"].get("phase") in ("Running", "Pending"):
            ns = p["metadata"]["namespace"]
            count[ns] = count.get(ns, 0) + 1
    rows: dict[str, dict] = {}
    for ns, qid in ns_of.items():
        q = qs.get(qid)
        r = rows.setdefault(qid, {"qid": qid, "title": q.title if q else "", "namespaces": [], "pods": 0, "mib": 0.0, "known": True})
        r["namespaces"].append(ns)
        r["pods"] += count.get(ns, 0)
        r["mib"] += mem.get(ns, 0)
        if count.get(ns) and ns not in mem:   # it has pods, but their node did not report
            r["known"] = False
    ours = {f"{CLUSTER_NAME}-control-plane", f"{CLUSTER_NAME}-worker", f"{CLUSTER_NAME}-worker2",
            "kind-registry", "kp-charts"}
    containers = []
    for line in stats_out.splitlines():
        name, _, m = line.partition("\t")
        containers.append({"name": name, "mib": _mib(m), "ours": name in ours})
    return {"questions": sorted(rows.values(), key=lambda r: (-r["mib"], -r["pods"])),
            "pods": sum(r["pods"] for r in rows.values()), "mib": sum(r["mib"] for r in rows.values()),
            "partial": not summaries or not all(summaries),   # some node did not report memory
            "system_pods": sum(n for ns, n in count.items() if ns not in ns_of),
            "containers": sorted(containers, key=lambda c: -c["mib"]),
            "docker_mib": int(info) / 2**20 if info.isdigit() else 0}


def cleanup(qids: list[str] | None = None, log=print) -> dict:
    """Free cluster memory: delete the namespaces and cluster objects of the given questions
    (default: every question that is set up). Course files, scores and exam reports are kept."""
    qs = load_questions()
    ns_of = _question_namespaces(qs)
    targets = sorted(set(ns_of.values()) if qids is None else set(ns_of.values()) & set(qids))
    names = sorted(ns for ns, qid in ns_of.items() if qid in targets)
    if not names:
        log("[cleanup] nothing to delete")
        return {"questions": [], "namespaces": 0}
    log(f"[cleanup] deleting {len(names)} namespaces of {len(targets)} questions: {', '.join(targets)}")
    r = kubectl("delete", "ns", *names, "--wait=false", "--ignore-not-found")
    if r.returncode != 0:
        log(r.stderr.strip())
    extra = [c for t in targets if t in qs for c in qs[t].cleanup if c]
    if extra:
        kubectl("delete", *extra, "--ignore-not-found", "--wait=false")
    kubectl("delete", "pv,storageclass,clusterrole,clusterrolebinding", "-l",
            f"{LABEL_KEY} in ({','.join(targets)})", "--ignore-not-found", "--wait=false")
    for t in targets:
        if t in qs and (qs[t].dir / "reset.sh").exists():
            _run(["bash", str(qs[t].dir / "reset.sh")], qs[t], log)
    left, deadline, last = set(names), time.time() + 300, -1
    while left and time.time() < deadline:
        r = kubectl("get", "ns", "-o", "name")
        if r.returncode == 0:
            left &= {x.split("/", 1)[1] for x in r.stdout.split()}
        if left and len(left) != last:
            last = len(left)
            log(f"[cleanup] waiting for {last} namespaces to finish deleting")
        if left:
            time.sleep(2)
    if left:
        raise RuntimeError("still deleting after 5 minutes: " + ", ".join(sorted(left)))
    log(f"[cleanup] done: {len(names)} namespaces deleted ✔")
    return {"questions": targets, "namespaces": len(names)}


# --------------------------------------------------------------------------- saved questions

_saved_lock = threading.Lock()


def saved() -> list[str]:
    try:
        return list(json.loads(SAVED_FILE.read_text()))
    except (OSError, ValueError):
        return []


def set_saved(qid: str, on: bool) -> bool:
    with _saved_lock:
        ids = [x for x in saved() if x != qid] + ([qid] if on else [])
        DATA_DIR.mkdir(exist_ok=True)
        SAVED_FILE.write_text(json.dumps(ids))
    return on


# --------------------------------------------------------------------------- session + history

def _session() -> dict:
    try:
        return json.loads(SESSION_FILE.read_text())
    except Exception:
        return {}


def _session_save(s: dict) -> None:
    DATA_DIR.mkdir(exist_ok=True)
    SESSION_FILE.write_text(json.dumps(s, indent=1))


def _session_drop(qid: str) -> None:
    s = _session()
    s.get("started", {}).pop(qid, None)
    s.get("hints", {}).pop(qid, None)
    if qid in s.get("solution", []):
        s["solution"].remove(qid)
    _session_save(s)


def note_hint(qid: str, n: int) -> None:
    s = _session()
    h = s.setdefault("hints", {})
    h[qid] = max(h.get(qid, 0), n)
    _session_save(s)


def solved_since_setup(qid: str) -> bool:
    """True when a passing attempt was recorded since the question was last set up
    (or, if it was never set up through kp, when its latest attempt passed)."""
    started = _session().get("started", {}).get(qid)
    mine = [a for a in attempts() if a.get("qid") == qid]
    if started is not None:
        return any(a.get("passed") and a.get("ts", 0) >= started for a in mine)
    return bool(mine) and bool(mine[-1].get("passed"))


def note_solution(qid: str) -> bool:
    """Record that the solution was viewed, unless it was already solved since setup
    (reviewing a solution after solving is not assistance). Returns True if recorded."""
    if solved_since_setup(qid):
        return False
    s = _session()
    sol = s.setdefault("solution", [])
    if qid not in sol:
        sol.append(qid)
    _session_save(s)
    return True


def session() -> dict:
    return _session()


def set_exam(exam: dict | None) -> None:
    s = _session()
    if exam is None:
        s.pop("exam", None)
    else:
        s["exam"] = exam
    _session_save(s)


def attempts() -> list[dict]:
    if not ATTEMPTS_FILE.exists():
        return []
    out = []
    for line in ATTEMPTS_FILE.read_text().splitlines():
        try:
            out.append(json.loads(line))
        except Exception:
            pass
    return out


def exam_history() -> list[dict]:
    if not EXAMS_FILE.exists():
        return []
    return [json.loads(l) for l in EXAMS_FILE.read_text().splitlines() if l.strip()]


def record_exam(rec: dict) -> None:
    DATA_DIR.mkdir(exist_ok=True)
    with EXAMS_FILE.open("a") as f:
        f.write(json.dumps(rec) + "\n")


def best_exams() -> dict[str, dict]:
    """Best submitted result per exam set, with the number of times it was taken."""
    out: dict[str, dict] = {}
    for e in exam_history():
        b = out.get(e["set"])
        n = (b["taken"] if b else 0) + 1
        if b is None or e["pct"] > b["pct"]:
            b = {"exam_id": e["exam_id"], "pct": e["pct"], "score": e["score"], "max": e["max"], "passed": e["passed"]}
        out[e["set"]] = {**b, "taken": n}
    return out


def _mean(xs: list) -> int:
    return round(sum(xs) / len(xs)) if xs else 0


def stats() -> dict:
    """Aggregate attempts into per-topic and per-question weakness data."""
    atts = attempts()
    qs = load_questions()
    latest: dict[str, dict] = {}
    best: dict[str, dict] = {}
    for a in atts:
        latest[a["qid"]] = a
        if a["qid"] not in best or a["pct"] > best[a["qid"]]["pct"]:
            best[a["qid"]] = a
    topics: dict[str, dict] = {}
    for a in atts:
        for t in a.get("topics", []):
            d = topics.setdefault(t, {"topic": t, "attempts": 0, "first_try_fail": 0,
                                      "assisted": 0, "failed_checks": {}})
            d["attempts"] += 1
            if a.get("hints_viewed") or a.get("solution_viewed"):
                d["assisted"] += 1
            for c in a["checks"]:
                if not c["passed"]:
                    key = f"{a['qid']}: {c['name']}"
                    d["failed_checks"][key] = d["failed_checks"].get(key, 0) + 1
    # first-try failures: first attempt per question was not a pass
    seen = set()
    for a in atts:
        if a["qid"] in seen:
            continue
        seen.add(a["qid"])
        if not a["passed"]:
            for t in a.get("topics", []):
                topics[t]["first_try_fail"] += 1
    topic_rows = []
    for d in topics.values():
        # average of the BEST score per question, so a bad retry never lowers progress
        d["avg_pct"] = _mean([b["pct"] for b in best.values() if d["topic"] in b.get("topics", [])])
        d["failed_checks"] = sorted(d["failed_checks"].items(), key=lambda x: -x[1])[:8]
        topic_rows.append(d)
    topic_rows.sort(key=lambda d: (d["avg_pct"], -d["first_try_fail"]))
    all_topics = sorted({t for q in qs.values() for t in q.topics})
    untried = [t for t in all_topics if t not in topics]
    dom_rows = []
    for key, (name, weight) in DOMAINS.items():
        in_dom = [q.id for q in qs.values() if key in q.domains]
        dats = [a for a in atts if a["qid"] in in_dom]
        dom_rows.append({
            "key": key, "name": name, "weight": weight, "questions": len(in_dom),
            "tried": sum(1 for i in in_dom if i in latest), "attempts": len(dats),
            "avg_pct": _mean([best[i]["pct"] for i in in_dom if i in best]),
        })
    return {
        "domains": dom_rows,
        "attempts": len(atts),
        "questions_total": len(qs),
        "questions_tried": len(latest),
        "questions_passed": sum(1 for b in best.values() if b["passed"]),
        "topics": topic_rows,
        "untried_topics": untried,
        "latest": {k: {"pct": v["pct"], "passed": v["passed"], "ts": v["ts"]} for k, v in latest.items()},
        "best": {k: {"pct": v["pct"], "passed": v["passed"]} for k, v in best.items()},
    }


# --------------------------------------------------------------------------- cluster

EXPECTED_CONTEXT = "kind-ckad"


def kube_context_status() -> dict:
    """The user's CURRENT kubectl context (not the forced --context the engine uses). Never changes it."""
    cur = None
    if shutil.which("kubectl"):
        try:
            r = subprocess.run(["kubectl", "config", "current-context"], capture_output=True, text=True, timeout=5)
            cur = r.stdout.strip() if r.returncode == 0 else ""
        except (subprocess.TimeoutExpired, OSError):
            cur = None
    return {"current": cur or "", "expected": EXPECTED_CONTEXT, "ok": cur == EXPECTED_CONTEXT}


def cluster_status() -> dict:
    r = kubectl("get", "nodes", "-o", "json", timeout=10) if shutil.which("kubectl") else None
    if not r or r.returncode != 0:
        return {"ok": False, "context": KCTX, "error": (r.stderr.strip() if r else "kubectl missing")[:300]}
    nodes = json.loads(r.stdout)["items"]
    return {
        "ok": True, "context": KCTX,
        "nodes": [{"name": n["metadata"]["name"],
                   "ready": any(c["type"] == "Ready" and c["status"] == "True" for c in n["status"]["conditions"]),
                   "version": n["status"]["nodeInfo"]["kubeletVersion"]} for n in nodes],
    }
