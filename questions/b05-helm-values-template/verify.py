import re
import subprocess
from kcheck import *
c = Checker()


def wrong(*rows, other=""):
    """Grader message from (field, found, wanted) rows, naming only the mismatches."""
    return ", ".join(f"{f}={g!r} (want {w!r})" for f, g, w in rows if g != w) or other

ns = "b05-helm"


def hjson(*a):
    p = subprocess.run(["helm", "--kube-context", KCTX, "-n", ns, *a, "-o", "json"], capture_output=True, text=True)
    try:
        return json.loads(p.stdout) if p.returncode == 0 else None
    except Exception:
        return None


dv = read("values-default.yaml") or ""
c.check("values-default.yaml holds the chart 1.1.0 defaults",
        all(s in dv for s in ("replicaCount: 1", "tag: 1.27-alpine", "type: ClusterIP", "podLabels")),
        "values-default.yaml missing or empty" if not dv else f"values-default.yaml lacks {[s for s in ('replicaCount: 1', 'tag: 1.27-alpine', 'type: ClusterIP', 'podLabels') if s not in dv]} (want the chart 1.1.0 defaults)")

rd = read("rendered.yaml") or ""
c.check("rendered.yaml has Deployment and Service rendered for release preview from chart 1.1.0",
        "kind: Deployment" in rd and "kind: Service" in rd and "name: preview" in rd and "webapp-1.1.0" in rd,
        "rendered.yaml missing or empty" if not rd else f"rendered.yaml lacks {[s for s in ('kind: Deployment', 'kind: Service', 'name: preview', 'webapp-1.1.0') if s not in rd]} (want release preview, chart 1.1.0)", weight=2)
c.check("rendered.yaml reflects the --set values (replicas: 3, nginx:1.27-alpine)",
        "replicas: 3" in rd and "nginx:1.27-alpine" in rd, "rendered.yaml missing or empty" if not rd else f"rendered.yaml lacks {[s for s in ('replicas: 3', 'nginx:1.27-alpine') if s not in rd]} (from --set replicaCount=3, image.tag=1.27-alpine)")
c.check("template step did not install anything named preview",
        get("deploy", "preview", ns) is None and not any(r["name"] == "preview" for r in (hjson("list") or [])),
        "a release or Deployment named preview exists in b05-helm; this step should only render")

ovt = read("override.yaml") or ""
p = subprocess.run(["helm", "template", "x", "kp/webapp", "--version", "1.1.0", "-f", str(course("override.yaml"))],
                   capture_output=True, text=True)
c.check("override.yaml is valid values that set replicaCount 2 and service.type ClusterIP",
        p.returncode == 0 and "replicas: 2" in p.stdout and re.search(r"^\s*type:\s*[\"']?ClusterIP", ovt, re.M) is not None,
        "override.yaml missing or empty" if not ovt else f"helm template with override.yaml failed: {p.stderr.strip()[:140]}" if p.returncode else f"override.yaml={ovt[:90]!r} (want replicaCount: 2 and service.type: ClusterIP)")

rel = [r for r in (hjson("list") or []) if r["name"] == "blog"]
c.check("release blog is deployed from chart webapp-1.1.0",
        len(rel) == 1 and rel[0]["status"] == "deployed" and rel[0]["chart"] == "webapp-1.1.0",
        "release blog not found in b05-helm" if not rel else wrong(("status", rel[0].get("status"), "deployed"), ("chart", rel[0].get("chart"), "webapp-1.1.0")), weight=2)
vals = hjson("get", "values", "blog") or {}
c.check("blog supplied values are replicaCount=2, service.type=ClusterIP, image.tag=1.26-alpine",
        vals == {"replicaCount": 2, "service": {"type": "ClusterIP"}, "image": {"tag": "1.26-alpine"}},
        f"supplied values={vals} (want only replicaCount=2, service.type=ClusterIP, image.tag=1.26-alpine)"[:200], weight=2)
ok = wait_until(lambda: (lambda d: jp(d, "status.readyReplicas") == 2 and jp(d, "status.replicas") == 2)(get("deploy", "blog", ns)), 60)
d = get("deploy", "blog", ns)
c.check("Deployment blog has 2 ready replicas", bool(ok), "Deployment blog not found in b05-helm" if d is None else f"readyReplicas={jp(d, 'status.readyReplicas')}, replicas={jp(d, 'status.replicas')} (want 2 and 2)")
c.check("Deployment blog runs nginx:1.26-alpine", bool(d) and jp(container(d), "image") == "nginx:1.26-alpine",
        f"image={jp(container(d), 'image')!r} (want 'nginx:1.26-alpine')" if d else "Deployment blog not found in b05-helm")
uv = read("user-values.txt") or ""
c.check("user-values.txt shows only the supplied values",
        "1.26-alpine" in uv and "replicaCount: 2" in uv and "pullPolicy" not in uv and "podLabels" not in uv,
        "user-values.txt missing or empty" if not uv else f"user-values.txt lacks {[s for s in ('1.26-alpine', 'replicaCount: 2') if s not in uv]}, has chart defaults {[s for s in ('pullPolicy', 'podLabels') if s in uv]} (want only supplied values)", weight=2)
c.done()
