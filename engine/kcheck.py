"""Helper library for question verifiers (questions/*/verify.py).

A verifier builds a Checker, calls c.check(...) for each requirement, then c.done().
Every helper swallows errors and returns None/False so one broken lookup never
crashes the whole grade.

    from kcheck import *
    c = Checker()
    pod = get("pod", "scanner", "q02-parcel")
    c.check("Pod web exists", pod is not None)
    c.check("image is nginx:1.27-alpine", jp(pod, "spec.containers.0.image") == "nginx:1.27-alpine")
    c.done()
"""
from __future__ import annotations

import base64
import json
import os
import subprocess
import time
from pathlib import Path

KCTX = os.environ.get("KCTX", "kind-ckad")
COURSE = Path(os.environ.get("COURSE_DIR", "."))
PROBE_NS = "kp-system"
PROBE_POD = "probe"


# ------------------------------------------------------------------ kubectl access

def kubectl(*args: str, input: str | None = None, timeout: int = 60) -> tuple[int, str, str]:
    try:
        p = subprocess.run(["kubectl", "--context", KCTX, *args], input=input, capture_output=True,
                           text=True, timeout=timeout)
        return p.returncode, p.stdout, p.stderr
    except subprocess.TimeoutExpired:
        return 124, "", "timeout"


def get(kind: str, name: str | None = None, ns: str | None = None, selector: str | None = None):
    """Return the object (dict) or, without name, the list of items. None if missing."""
    args = ["get", kind]
    if name:
        args.append(name)
    if ns:
        args += ["-n", ns]
    if selector:
        args += ["-l", selector]
    rc, out, _ = kubectl(*args, "-o", "json")
    if rc != 0:
        return None
    obj = json.loads(out)
    return obj.get("items", []) if not name else obj


def items(kind: str, ns: str | None = None, selector: str | None = None) -> list:
    return get(kind, None, ns, selector) or []


def jp(obj, path: str, default=None):
    """Tiny path lookup: jp(pod, 'spec.containers.0.image'). Keys with dots: use '|' separator."""
    if obj is None:
        return default
    parts = path.split("|") if "|" in path else path.split(".")
    cur = obj
    for p in parts:
        if isinstance(cur, list):
            try:
                cur = cur[int(p)]
            except (ValueError, IndexError):
                return default
        elif isinstance(cur, dict):
            if p not in cur:
                return default
            cur = cur[p]
        else:
            return default
    return cur


def container(obj, name: str | None = None, init: bool = False):
    """Find a container in a Pod or a workload (Deployment/Job/...) by name (or the first)."""
    spec = obj.get("spec", {}) if obj else {}
    if "template" in spec:
        spec = spec["template"]["spec"]
    if "jobTemplate" in spec:
        spec = spec["jobTemplate"]["spec"]["template"]["spec"]
    lst = spec.get("initContainers" if init else "containers", []) or []
    for c in lst:
        if name is None or c.get("name") == name:
            return c
    return None


def pod_spec(obj):
    spec = obj.get("spec", {}) if obj else {}
    if "template" in spec:
        return spec["template"]["spec"]
    if "jobTemplate" in spec:
        return spec["jobTemplate"]["spec"]["template"]["spec"]
    return spec


def pods_of(ns: str, selector: str) -> list:
    return [p for p in items("pods", ns, selector) if not p["metadata"].get("deletionTimestamp")]


def is_ready(pod) -> bool:
    for c in jp(pod, "status.conditions", []) or []:
        if c["type"] == "Ready":
            return c["status"] == "True"
    return False


def deploy_ready(ns: str, name: str) -> bool:
    d = get("deploy", name, ns)
    if not d:
        return False
    want = jp(d, "spec.replicas", 1)
    st = d.get("status", {})
    return (st.get("readyReplicas", 0) == want and st.get("updatedReplicas", 0) == want
            and st.get("availableReplicas", 0) == want and st.get("replicas", 0) == want)


def wait_until(fn, timeout: float = 30, every: float = 2):
    end = time.time() + timeout
    while True:
        try:
            v = fn()
        except Exception:
            v = None
        if v or time.time() > end:
            return v
        time.sleep(every)


def secret_data(ns: str, name: str) -> dict:
    s = get("secret", name, ns)
    if not s:
        return {}
    return {k: base64.b64decode(v).decode(errors="replace") for k, v in (s.get("data") or {}).items()}


def exec_(ns: str, pod: str, cmd: list[str], container_name: str | None = None, timeout: int = 20):
    args = ["exec", "-n", ns, pod]
    if container_name:
        args += ["-c", container_name]
    rc, out, err = kubectl(*args, "--", *cmd, timeout=timeout)
    return rc, out + err


def logs(ns: str, pod: str, container_name: str | None = None, tail: int | None = None) -> str:
    args = ["logs", "-n", ns, pod]
    if container_name:
        args += ["-c", container_name]
    if tail:
        args += [f"--tail={tail}"]
    rc, out, err = kubectl(*args)
    return out if rc == 0 else ""


def ensure_probe() -> bool:
    """A long-running curl pod in kp-system used to test Services from inside the cluster."""
    rc, out, _ = kubectl("get", "pod", PROBE_POD, "-n", PROBE_NS, "-o", "jsonpath={.status.phase}")
    if rc == 0 and out == "Running":
        return True
    kubectl("create", "ns", PROBE_NS)
    kubectl("run", PROBE_POD, "-n", PROBE_NS, "--image=nginx:1.27-alpine", "--restart=Always",
            "--command", "--", "sleep", "infinity")
    rc, _, _ = kubectl("wait", "pod", PROBE_POD, "-n", PROBE_NS, "--for=condition=Ready", "--timeout=90s",
                       timeout=100)
    return rc == 0


def curl(url: str, timeout: int = 5) -> tuple[bool, str]:
    """HTTP GET from inside the cluster (via the probe pod). Returns (ok, body)."""
    ensure_probe()
    rc, out = exec_(PROBE_NS, PROBE_POD, ["curl", "-s", "-f", "-m", str(timeout), url], timeout=timeout + 10)
    return rc == 0, out


def curl_from(ns: str, pod: str, url: str, timeout: int = 4) -> tuple[bool, str]:
    """HTTP GET from a specific pod using busybox/alpine wget (present in busybox, nginx:alpine, httpd:alpine)."""
    rc, out = exec_(ns, pod, ["wget", "-q", "-O-", "-T", str(timeout), url], timeout=timeout + 10)
    return rc == 0, out


# ------------------------------------------------------------------ files

def can_i(sa: str, verb: str, resource: str, ns: str, subresource: str = "") -> bool | None:
    """May ServiceAccount "namespace:name" do this in ns? None when the API server gave no answer."""
    args = ["auth", "can-i", verb, resource, "-n", ns, f"--as=system:serviceaccount:{sa}"]
    out = kubectl(*args, *([f"--subresource={subresource}"] if subresource else []))[1].strip()
    return {"yes": True, "no": False}.get(out.split(" ")[0] if out else "")


def course(rel: str) -> Path:
    return COURSE / rel


def read(rel: str) -> str | None:
    p = course(rel)
    try:
        return p.read_text()
    except Exception:
        return None


def yaml_docs(rel: str) -> list:
    """Parse a YAML file through kubectl (no PyYAML needed). Returns list of objects ([] if invalid)."""
    p = course(rel)
    if not p.exists():
        return []
    rc, out, _ = kubectl("create", "--dry-run=client", "-o", "json", "-f", str(p), "--validate=false")
    if rc != 0:
        return []
    # multi-document YAML comes back as several concatenated JSON objects
    docs, dec, i = [], json.JSONDecoder(), 0
    while i < len(out):
        while i < len(out) and out[i].isspace():
            i += 1
        if i >= len(out):
            break
        obj, i = dec.raw_decode(out, i)
        docs.extend(obj.get("items", []) if obj.get("kind") == "List" else [obj])
    return docs


def yaml_doc(rel: str, kind: str | None = None):
    for d in yaml_docs(rel):
        if kind is None or d.get("kind") == kind:
            return d
    return None


def run_script(rel: str, timeout: int = 30) -> tuple[int, str]:
    p = course(rel)
    if not p.exists():
        return 127, ""
    try:
        r = subprocess.run(["sh", str(p)], capture_output=True, text=True, timeout=timeout,
                           env={**os.environ, "KUBECONFIG": os.environ.get("KUBECONFIG", str(Path.home() / ".kube/config"))})
        return r.returncode, r.stdout
    except subprocess.TimeoutExpired:
        return 124, ""


# ------------------------------------------------------------------ checker

def wrong(*rows) -> str:
    """Message for (name, found, wanted) rows that differ; empty when all match."""
    return ", ".join(f"{n}={got!r} (want {want!r})" for n, got, want in rows if got != want)


def ready_info(d, want: int) -> str:
    if not d:
        return "Deployment not found"
    return (f"want {want} ready and updated replicas, found replicas={jp(d, 'spec.replicas')} "
            f"ready={jp(d, 'status.readyReplicas', 0)} updated={jp(d, 'status.updatedReplicas', 0)}")


class Checker:
    def __init__(self):
        self.results: list[dict] = []

    def check(self, name: str, cond, detail: str = "", weight: int = 1):
        try:
            ok = bool(cond() if callable(cond) else cond)
        except Exception as e:  # a crashing lookup is a failed check
            ok, detail = False, f"{detail} (error: {e})".strip()
        self.results.append({"name": name, "passed": ok, "detail": "" if ok else detail, "weight": weight})
        return ok

    def done(self):
        print("KP_RESULT " + json.dumps(self.results), flush=True)


__all__ = [n for n in dir() if not n.startswith("_")] + ["json", "time", "base64", "os"]
