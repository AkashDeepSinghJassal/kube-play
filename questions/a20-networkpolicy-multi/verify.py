import kcheck
from kcheck import *
c = Checker()


seen = {}  # Pods looked up below, used only for the messages


def get(kind, name=None, ns=None, selector=None):
    obj = kcheck.get(kind, name, ns, selector)
    seen[name] = obj
    return obj


def changed_labels():
    want = {"frontend": "frontend", "backend": "backend", "db": "db", "tester": "other"}
    return "; ".join(f"Pod {n} tier={jp(o, 'metadata.labels.tier')!r} (want {want[n]!r})"
                     for n, o in seen.items() if n in want and jp(o, "metadata.labels.tier") != want[n])


A, C = "a20-np", "a20-clients"
c.check("Pods and labels untouched", all(jp(get("pod", t, A), "metadata.labels.tier") == l for t, l in (("frontend", "frontend"), ("backend", "backend"), ("db", "db"), ("tester", "other"))),
        changed_labels())
c.check("at least 4 NetworkPolicies in a20-np", len(items("networkpolicy", A)) >= 4, f"found {len(items('networkpolicy', A))} NetworkPolicies (want at least 4)")
c.check("no egress restriction added", not any("Egress" in (jp(n, "spec.policyTypes", []) or []) for n in items("networkpolicy", A)), "a NetworkPolicy in a20-np lists Egress in policyTypes (only Ingress rules expected)")

# (name, from-ns, from-pod, target svc, expected-allowed, weight)
matrix = [
    ("client->frontend", C, "client", "frontend", True, 2),
    ("frontend->backend", A, "frontend", "backend", True, 2),
    ("backend->db", A, "backend", "db", True, 2),
    ("client->db", C, "client", "db", False, 2),
    ("tester->backend", A, "tester", "backend", False, 2),
    ("tester->frontend", A, "tester", "frontend", False, 1),
    ("client->backend", C, "client", "backend", False, 1),
    ("frontend->db", A, "frontend", "db", False, 1),
    ("backend->frontend", A, "backend", "frontend", False, 1),
    ("tester->db", A, "tester", "db", False, 1),
]
for name, ns, pod, svc, want, w in matrix:
    ok, _ = curl_from(ns, pod, f"http://{svc}.{A}", 3)
    c.check(f"{name} is {'allowed' if want else 'blocked'}", ok == want, f"{pod} ({ns}) -> http://{svc}.{A} was {'allowed' if ok else 'blocked'}, want {'allowed' if want else 'blocked'}", weight=w)

lines = {}
for l in (read("matrix.txt") or "").splitlines():
    if ":" in l:
        k_, v = l.rsplit(":", 1)
        lines[k_.strip()] = v.strip().upper()
want = {"client->frontend": "ALLOW", "frontend->backend": "ALLOW", "backend->db": "ALLOW", "client->db": "DENY", "tester->backend": "DENY"}
c.check("matrix.txt records the five connections correctly", lines == want, ("matrix.txt: " + (", ".join(f"{k}={lines.get(k)} (want {v})" for k, v in want.items() if lines.get(k) != v)
             or f"unexpected extra lines: {[k for k in lines if k not in want]}"))[:200], weight=3)
c.done()
