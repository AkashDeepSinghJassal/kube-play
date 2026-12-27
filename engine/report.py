"""Exam reports: capture what the user actually built, so a finished exam can be reviewed
after its namespaces are gone.

Flow: capture() right after exam setup (the baseline) and again just before grading, then
build() stores one self-contained JSON file per exam in data/exams/.
"""
from __future__ import annotations

import calendar
import difflib
import json
import time
from concurrent.futures import ThreadPoolExecutor

import core

REPORT_DIR = core.DATA_DIR / "exams"
KINDS = ("deployments,statefulsets,daemonsets,jobs,cronjobs,pods,services,ingresses,networkpolicies,"
         "configmaps,secrets,serviceaccounts,roles,rolebindings,persistentvolumeclaims,"
         "resourcequotas,limitranges,horizontalpodautoscalers,poddisruptionbudgets")
MAX_FILE = 32 * 1024
MAX_FILES = 60

DROP_META = {"managedFields", "uid", "resourceVersion", "creationTimestamp", "generation", "selfLink"}
DROP_ANN = {"kubectl.kubernetes.io/last-applied-configuration", "deployment.kubernetes.io/revision",
            "deprecated.daemonset.template.generation", "pv.kubernetes.io/bind-completed",
            "pv.kubernetes.io/bound-by-controller"}
# values the API server fills in; hiding them keeps the YAML close to what was typed
DEFAULTS = {
    "terminationMessagePath": "/dev/termination-log", "terminationMessagePolicy": "File",
    "dnsPolicy": "ClusterFirst", "schedulerName": "default-scheduler", "restartPolicy": "Always",
    "terminationGracePeriodSeconds": 30, "progressDeadlineSeconds": 600, "revisionHistoryLimit": 10,
    "securityContext": {}, "resources": {}, "enableServiceLinks": True, "preemptionPolicy": "PreemptLowerPriority",
    "priority": 0, "internalTrafficPolicy": "Cluster", "ipFamilyPolicy": "SingleStack",
    "sessionAffinity": "None", "podReplacementPolicy": "TerminatingOrFailed", "completionMode": "NonIndexed",
}
DROP_ANY = {"clusterIPs", "ipFamilies"}


# --------------------------------------------------------------------------- YAML output (no PyYAML)

def _scalar(v) -> str:
    if v is None:
        return "null"
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (int, float)):
        return str(v)
    s = str(v)
    plain = s and s == s.strip() and not s[0] in "!&*?|>@`\"'%#{}[],-:" and ": " not in s and " #" not in s \
        and not s.endswith(":") and "\n" not in s and "\t" not in s
    if plain and s.lower() not in ("true", "false", "null", "yes", "no", "on", "off", "y", "n", "~"):
        try:
            float(s)
        except ValueError:
            return s
    return json.dumps(s, ensure_ascii=False)


def to_yaml(o, ind: int = 0) -> str:
    pad = "  " * ind
    out = []
    if isinstance(o, dict):
        for k, v in o.items():
            key = _scalar(str(k))
            if isinstance(v, (dict, list)) and v:
                out.append(f"{pad}{key}:\n" + to_yaml(v, ind if isinstance(v, list) else ind + 1))
            elif isinstance(v, str) and "\n" in v and v.strip() and not v[0].isspace():
                chomp = "|" if v.endswith("\n") else "|-"
                body = "\n".join(("  " * (ind + 1) + l) if l else "" for l in v.rstrip("\n").split("\n"))
                out.append(f"{pad}{key}: {chomp}\n{body}")
            else:
                out.append(f"{pad}{key}: " + ("{}" if v == {} else "[]" if v == [] else _scalar(v)))
    else:
        for v in o:
            if isinstance(v, (dict, list)) and v:
                body = to_yaml(v, ind + 1)
                out.append(f"{pad}- " + body[len(pad) + 2:])
            else:
                out.append(f"{pad}- " + ("{}" if v == {} else "[]" if v == [] else _scalar(v)))
    return "\n".join(out)


# --------------------------------------------------------------------------- capture

def _prune(o):
    if isinstance(o, dict):
        return {k: _prune(v) for k, v in o.items()
                if k not in DROP_ANY and not (k in DEFAULTS and DEFAULTS[k] == v and type(DEFAULTS[k]) is type(v))}
    if isinstance(o, list):
        return [_prune(x) for x in o]
    return o


def _clean(obj: dict) -> dict:
    """The object as a person would write it: no status, server bookkeeping or default values."""
    o = {k: v for k, v in obj.items() if k != "status"}
    meta = {k: v for k, v in o.get("metadata", {}).items() if k not in DROP_META}
    ann = {k: v for k, v in (meta.pop("annotations", None) or {}).items() if k not in DROP_ANN}
    if ann:
        meta["annotations"] = ann
    o["metadata"] = meta
    kind = o.get("kind")
    if kind == "Secret":
        if o.get("type") == "helm.sh/release.v1":
            o["data"] = "(Helm release record)"
        elif o.get("type") == "kubernetes.io/service-account-token":
            o["data"] = "(token omitted)"
    spec = o.get("spec")
    if isinstance(spec, dict):
        spec = dict(spec)
        if kind == "Service" and spec.get("clusterIP") != "None":
            spec.pop("clusterIP", None)
        if kind == "Pod":
            vols = [v for v in spec.get("volumes", []) if not v["name"].startswith("kube-api-access-")]
            spec["volumes"] = vols
            if not vols:
                spec.pop("volumes")
            for key in ("containers", "initContainers"):
                if key in spec:
                    spec[key] = [{k: v for k, v in {**c, "volumeMounts": [
                        m for m in c.get("volumeMounts", []) if not m["name"].startswith("kube-api-access-")]}.items()
                        if k != "volumeMounts" or v} for c in spec[key]]
            tol = [t for t in spec.get("tolerations", [])
                   if t.get("key") not in ("node.kubernetes.io/not-ready", "node.kubernetes.io/unreachable")]
            spec["tolerations"] = tol
            if not tol:
                spec.pop("tolerations")
        o["spec"] = _prune(spec)
    return o


def _skip(obj: dict) -> bool:
    kind, name = obj["kind"], obj["metadata"]["name"]
    if kind == "ConfigMap" and name == "kube-root-ca.crt":
        return True
    if kind == "ServiceAccount" and name == "default":
        return True
    # Pods of a Deployment, Jobs of a CronJob: the owner is what the user wrote
    return any(r.get("controller") for r in obj["metadata"].get("ownerReferences", []))


def _ts(s: str | None) -> float:
    try:
        return calendar.timegm(time.strptime((s or "")[:19], "%Y-%m-%dT%H:%M:%S"))
    except ValueError:
        return 0.0


def _entry(obj: dict) -> dict:
    md = obj["metadata"]
    # last time a client (not a controller) wrote the object
    edits = [_ts(f.get("time")) for f in md.get("managedFields", [])
             if f.get("subresource") != "status" and f.get("manager", "").startswith(("kubectl", "helm"))]
    return {"kind": obj["kind"], "name": md["name"], "ns": md.get("namespace", ""),
            "created": _ts(md.get("creationTimestamp")), "edited": max(edits, default=0.0),
            "yaml": to_yaml(_clean(obj))}


def _pod_state(p: dict) -> dict:
    st = p.get("status", {})
    cs = st.get("containerStatuses", []) or []
    why = st.get("reason", "")
    for c in (st.get("initContainerStatuses", []) or []) + cs:
        for s in (c.get("state", {}).get("waiting"), c.get("state", {}).get("terminated")):
            if s and s.get("reason") not in (None, "Completed") and not why:
                why = s["reason"]
    if not why and st.get("phase") == "Pending":
        why = next((c.get("message", "") for c in st.get("conditions", []) if c.get("status") == "False"), "")
    return {"name": p["metadata"]["name"], "ns": p["metadata"]["namespace"], "phase": st.get("phase", "?"),
            "ready": f"{sum(1 for c in cs if c.get('ready'))}/{len(p['spec']['containers'])}",
            "restarts": sum(c.get("restartCount", 0) for c in cs), "why": why[:300]}


def _files(q) -> dict:
    out: dict[str, dict] = {}
    if not q.course_dir.is_dir():
        return out
    for p in sorted(q.course_dir.rglob("*")):
        rel = p.relative_to(q.course_dir)
        if ".git" in rel.parts or p.is_symlink() or not p.is_file():
            continue
        if len(out) >= MAX_FILES:
            break
        st = p.stat()
        try:
            text = p.read_bytes()[:MAX_FILE].decode("utf-8", errors="strict" if st.st_size <= MAX_FILE else "ignore")
            if "\0" in text:
                raise ValueError
        except (ValueError, OSError):
            text = f"(binary or unreadable file, {st.st_size} bytes)"
        if st.st_size > MAX_FILE:
            text += f"\n... (cut, {st.st_size} bytes in total)"
        out[str(rel)] = {"text": text, "mtime": st.st_mtime}
    return out


def _items(*args: str) -> list[dict]:
    r = core.kubectl("get", *args, "-o", "json", timeout=90)
    if r.returncode != 0 and not r.stdout.strip():
        raise RuntimeError(r.stderr.strip()[:300] or "kubectl get failed")
    if not r.stdout.strip():
        return []
    d = json.loads(r.stdout)
    return d["items"] if d.get("kind", "").endswith("List") else [d]


def capture(qs: list) -> dict:
    """{qid: {objects, pods, files}} for the given questions, using a handful of kubectl calls."""
    owner = {ns: q.id for q in qs for ns in q.namespaces}
    named = {c: q.id for q in qs for c in q.cleanup if c and not c.startswith("crd/")}
    out = {q.id: {"objects": [], "pods": [], "files": _files(q)} for q in qs}
    crds = [c[4:] for q in qs for c in q.cleanup if c.startswith("crd/")]

    def cluster_scoped():
        return _items(*named, "--ignore-not-found") if named else []

    def customs():
        have = set(core.kubectl("get", "crd", "-o", "name").stdout.split()) if crds else set()
        have = [c for c in crds if f"customresourcedefinition.apiextensions.k8s.io/{c}" in have]
        return _items(",".join(have), "-A") if have else []

    def crd_objects():
        return _items(*[f"crd/{c}" for c in crds], "--ignore-not-found") if crds else []

    with ThreadPoolExecutor(4) as ex:
        main = ex.submit(_items, KINDS, "-A")
        extra = [ex.submit(f) for f in (cluster_scoped, customs, crd_objects)]
        objs = main.result() + [o for f in extra for o in f.result()]
    by_name = {}
    for c, qid in named.items():
        by_name[c.split("/", 1)[1]] = qid
    for q in qs:
        for c in q.cleanup:
            if c.startswith("crd/"):
                by_name[c[4:]] = q.id
    for o in objs:
        ns = o["metadata"].get("namespace")
        qid = owner.get(ns) if ns else by_name.get(o["metadata"]["name"])
        if qid is None:
            continue
        if o["kind"] == "Pod":
            out[qid]["pods"].append(_pod_state(o))
        if not _skip(o):
            out[qid]["objects"].append(_entry(o))
    return out


# --------------------------------------------------------------------------- compare

def _diff(a: str, b: str) -> str:
    return "\n".join(list(difflib.unified_diff(a.splitlines(), b.splitlines(), lineterm="", n=3))[2:])


def changes(before: dict | None, after: dict, started: float) -> list[dict]:
    """What the user added, changed or removed. Without a baseline, fall back to timestamps."""
    out = []
    old = {(o["kind"], o["ns"], o["name"]): o for o in (before or {}).get("objects", [])}
    seen = set()
    for o in after["objects"]:
        key = (o["kind"], o["ns"], o["name"])
        seen.add(key)
        row = {"type": "object", "kind": o["kind"], "ns": o["ns"], "name": o["name"], "text": o["yaml"]}
        if before is not None:
            if key not in old:
                out.append({**row, "status": "added"})
            elif old[key]["yaml"] != o["yaml"]:
                out.append({**row, "status": "changed", "diff": _diff(old[key]["yaml"], o["yaml"])})
            elif o["created"] > old[key]["created"]:
                out.append({**row, "status": "recreated"})
        elif o["created"] > started:
            out.append({**row, "status": "added"})
        elif o["edited"] > started:
            out.append({**row, "status": "changed"})
    for key, o in old.items():
        if key not in seen:
            out.append({"type": "object", "kind": o["kind"], "ns": o["ns"], "name": o["name"],
                        "text": o["yaml"], "status": "removed"})
    oldf = (before or {}).get("files", {})
    for name, f in after["files"].items():
        row = {"type": "file", "name": name, "text": f["text"]}
        if before is not None:
            if name not in oldf:
                out.append({**row, "status": "added"})
            elif oldf[name]["text"] != f["text"]:
                out.append({**row, "status": "changed", "diff": _diff(oldf[name]["text"], f["text"])})
        elif f["mtime"] > started:
            out.append({**row, "status": "written"})
    for name, f in oldf.items():
        if name not in after["files"]:
            out.append({"type": "file", "name": name, "text": f["text"], "status": "removed"})
    return out


# --------------------------------------------------------------------------- store + load

def _path(exam_id: str, suffix: str = ""):
    return REPORT_DIR / f"{exam_id}{suffix}.json"


def _write(path, data) -> None:
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data))
    tmp.replace(path)


def save_baseline(exam_id: str, qs: list) -> None:
    _write(_path(exam_id, ".baseline"), capture(qs))


def drop_baseline(exam_id: str) -> None:
    _path(exam_id, ".baseline").unlink(missing_ok=True)


def load_baseline(exam_id: str) -> dict | None:
    try:
        return json.loads(_path(exam_id, ".baseline").read_text())
    except (OSError, ValueError):
        return None


def build(rec: dict, results: dict[str, dict], qs: dict, after: dict | None, before: dict | None,
          note: str = "", flags: list | None = None) -> dict:
    """rec: the exams.jsonl record. results: {qid: verify() result}."""
    rows, doms = [], {}
    for qid in rec["questions"]:
        r, q = results.get(qid), qs.get(qid)
        if not r:
            continue
        ch = changes((before or {}).get(qid) if before is not None else None, after[qid], rec["started"]) \
            if after and qid in after else None
        for d in (q.domains if q else []):
            t = doms.setdefault(d, {"key": d, "name": core.DOMAINS[d][0], "score": 0, "max": 0, "questions": []})
            t["score"] += r["score"]
            t["max"] += r["max"]
            t["questions"].append(qid)
        rows.append({
            "qid": qid, "title": r["title"], "topics": r.get("topics", []), "difficulty": r.get("difficulty", ""),
            "score": r["score"], "max": r["max"], "pct": r["pct"], "checks": r["checks"],
            "changes": ch, "pods": after[qid]["pods"] if after and qid in after else [],
            "flagged": qid in (flags or []),
            # None = unknown (nothing was captured)
            "attempted": None if ch is None else bool(ch),
            "task": q.task if q else "", "solution": q.solution if q else "",
        })
    for d in doms.values():
        d["pct"] = round(100 * d["score"] / d["max"]) if d["max"] else 0
    rep = {**rec, "rows": rows, "domains": sorted(doms.values(), key=lambda d: d["pct"]), "note": note}
    return rep


def save(rep: dict) -> None:
    _write(_path(rep["exam_id"]), rep)


def load(exam_id: str) -> dict | None:
    """The stored report, or one rebuilt from the attempt log for exams taken before reports existed."""
    rec = next((e for e in core.exam_history() if e["exam_id"] == exam_id), None)
    if rec is None:
        return None
    try:
        rep = json.loads(_path(exam_id).read_text())
        try:   # optional written review: {"overall": markdown, "questions": {qid: markdown}}
            rep["review"] = json.loads(_path(exam_id, ".review").read_text())
        except (OSError, ValueError):
            pass
        return rep
    except (OSError, ValueError):
        pass
    res = {a["qid"]: a for a in core.attempts() if a.get("exam_id") == exam_id}
    return build(rec, res, core.load_questions(), None, None,
                 "Your answers were not captured for this exam, so only the grading results are shown.")
