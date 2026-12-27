import tempfile

from kcheck import *

c = Checker()
ns = "q02-parcel"
pod = get("pod", "scanner-5", ns)
if pod:
    pod = wait_until(lambda: (lambda p: p if jp(p, "status.phase") == "Running" else None)(get("pod", "scanner-5", ns)), 20) or pod
ct = container(pod) or {}
lbl = jp(pod, "metadata.labels", {}) or {}
c.check("Pod scanner-5 exists with image nginx:1.27-alpine", jp(ct, "image") == "nginx:1.27-alpine",
        f"image={ct.get('image')}" if pod else "Pod scanner-5 not found in q02-parcel", weight=2)
c.check("labels app=scanner and hall=east", lbl.get("app") == "scanner" and lbl.get("hall") == "east",
        f"labels={lbl}" if pod else "Pod scanner-5 not found")
env = {e["name"]: e.get("value") for e in ct.get("env") or []}
c.check("environment variable MODE=fast", env.get("MODE") == "fast",
        f"MODE={env.get('MODE')!r}" if pod else "Pod scanner-5 not found")
c.check("scanner-5 is Running", jp(pod, "status.phase") == "Running",
        f"phase={jp(pod, 'status.phase')}" if pod else "Pod scanner-5 not found")


def run_elsewhere():
    """Run overview.sh while another Namespace than q02-parcel is selected."""
    rc, cfg, _ = kubectl("config", "view", "--raw", "--flatten")
    if rc != 0:
        return run_script("overview.sh")
    with tempfile.NamedTemporaryFile("w", suffix=".kubeconfig") as f:
        f.write(cfg)
        f.flush()
        kubectl("--kubeconfig", f.name, "config", "use-context", KCTX)
        kubectl("--kubeconfig", f.name, "config", "set-context", KCTX, "--namespace=default")
        old = os.environ.get("KUBECONFIG")
        os.environ["KUBECONFIG"] = f.name
        try:
            return run_script("overview.sh")
        finally:
            if old is None:
                del os.environ["KUBECONFIG"]
            else:
                os.environ["KUBECONFIG"] = old


script = (read("overview.sh") or "").strip()
rc, out = run_elsewhere() if script else (127, "")
lines = [l.split() for l in out.splitlines() if l.strip()]
header = bool(lines) and lines[0] == ["NAME", "IMAGE", "NODE"] and "kubectl" in script
c.check("overview.sh prints a table with the columns NAME, IMAGE, NODE", header,
        (f"first line of the output: {' '.join(lines[0])[:80]!r}" if lines else
         "the script printed no table (it is run while another Namespace is selected)") if script else "overview.sh is missing or empty", weight=2)
want = {p["metadata"]["name"]: [jp(p, "spec.containers.0.image"), jp(p, "spec.nodeName")] for p in pods_of(ns, "app=scanner")}
rows = {r[0]: r[1:] for r in lines[1:]}
c.check("the table lists exactly the scanner Pods with image and node", header and bool(want) and rows == want,
        f"listed: {sorted(rows)}, scanner Pods: {sorted(want)} (compare images and nodes too)" if header else "checked once the columns are right", weight=2)
name = (read("outdated.txt") or "").strip()
c.check("outdated.txt names the Pod with the old image", name.removeprefix("pod/") == "scanner-3",
        f"file contains {name[:60]!r}" if name else "outdated.txt is missing or empty", weight=2)
c.done()
