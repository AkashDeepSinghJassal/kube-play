import tempfile
from kcheck import *

c = Checker()
ns = "q24-airline"
d = get("deploy", "seat-map", ns)
replicas = jp(d, "spec.replicas")
c.check("Deployment seat-map has 3 replicas", replicas == 3, f"replicas={replicas}" if d else "Deployment seat-map not found", weight=2)
sa = jp(pod_spec(d), "serviceAccountName") if d else None
c.check("the Pods run as seat-sa", sa == "seat-sa", f"serviceAccountName={sa}" if d else "Deployment seat-map not found", weight=2)
ok = replicas == 3 and sa == "seat-sa" and wait_until(lambda: deploy_ready(ns, "seat-map"), 30)
c.check("all 3 replicas are ready", ok, ready_info(d, 3))

s = get("svc", "seat-map", ns)
named = {p.get("name"): p.get("containerPort") for p in (container(d) or {}).get("ports") or []}
ports = sorted((p.get("name"), p.get("port"), named.get(p.get("targetPort", p.get("port")), p.get("targetPort", p.get("port")))) for p in jp(s, "spec.ports", []) or [])
right = jp(s, "spec.type") == "ClusterIP" and ports == [("admin", 6061, 80), ("web", 6060, 80)]
c.check("Service seat-map has the ports web 6060 and admin 6061 to port 80", right,
        f"type={jp(s, 'spec.type')}, (name, port, targetPort)={ports}" if s else "Service seat-map not found", weight=2)
answers = lambda port: "It works" in curl(f"http://seat-map.{ns}:{port}/")[1]
c.check("the Service answers on both ports", s is not None and wait_until(lambda: answers(6060) and answers(6061), 12),
        "no answer on port 6060 or 6061" if s else "Service seat-map not found", weight=2)


def live_nodes():
    # wait until old Pods are gone, so that the list of Nodes is stable
    all_ = items("pods", ns, "app=seat-map")
    if any(p["metadata"].get("deletionTimestamp") for p in all_):
        return None
    return {jp(p, "spec.nodeName") for p in all_ if jp(p, "spec.nodeName")}


def run_elsewhere():
    """Run nodes.sh with another current Namespace than q24-airline."""
    rc, out, _ = kubectl("config", "view", "--minify", "--flatten", "-o", "json")
    if rc != 0:
        return run_script("nodes.sh")
    cfg = json.loads(out)
    cfg["contexts"][0]["context"]["namespace"] = "kube-public"
    old = os.environ.get("KUBECONFIG")
    with tempfile.NamedTemporaryFile("w", suffix=".json") as f:
        json.dump(cfg, f)
        f.flush()
        os.environ["KUBECONFIG"] = f.name
        try:
            return run_script("nodes.sh", 20)
        finally:
            os.environ.pop("KUBECONFIG")
            if old is not None:
                os.environ["KUBECONFIG"] = old


script = read("nodes.sh") or ""
good, detail = False, "nodes.sh is missing or empty"
if script:
    want = wait_until(live_nodes, 10) or set()
    out = run_elsewhere()[1]
    found = set(out.replace("'", " ").replace('"', " ").split())
    good = "kubectl" in script and bool(want) and found == want
    detail = f"with another current Namespace it printed {out.strip()[:120]!r}"
    if "kubectl" not in script:
        detail = "nodes.sh does not call kubectl"
c.check("nodes.sh prints only the Node names of the seat map Pods", good, detail, weight=3)
c.done()
