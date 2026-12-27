import subprocess

from kcheck import *

c = Checker()
ns = "q04-library"
chart = Path(__file__).resolve().parents[2] / "charts/repo/webapp-1.1.0.tgz"


def helm(*a, raw=False):
    p = subprocess.run(["helm", "--kube-context", KCTX, "-n", ns, *a, *([] if raw else ["-o", "json"])],
                       capture_output=True, text=True, timeout=30)
    if p.returncode != 0:
        return None
    return p.stdout if raw else json.loads(p.stdout or "null")


def lines(text):
    """The content of a manifest, without comments, separators and blank lines."""
    return [l.rstrip() for l in (text or "").splitlines() if l.strip() and l.strip() != "---" and not l.lstrip().startswith("#")]


rel = {r["name"]: r for r in helm("ls") or []}
book, ret = rel.get("handbook", {}), rel.get("returns", {})

# 1. values file and install
rendered = helm("template", "x", str(chart), "-f", str(course("handbook-values.yaml")), raw=True) if course("handbook-values.yaml").exists() else None
good_file = bool(rendered) and any(l.strip() == "replicas: 3" for l in rendered.splitlines()) \
    and any(l.strip(" -") == "port: 8080" for l in rendered.splitlines())
c.check("handbook-values.yaml sets 3 replicas and port 8080", good_file,
        "the chart does not get 3 replicas and Service port 8080 from this file" if rendered else "handbook-values.yaml is missing or not a valid values file")
c.check("handbook is installed from webapp 1.1.0", book.get("chart") == "webapp-1.1.0" and book.get("status") == "deployed",
        f"chart={book.get('chart')}, status={book.get('status')}" if book else "no release handbook", weight=2)
hv = (helm("get", "values", "handbook") or {}) if book else {}
ready = bool(book) and wait_until(lambda: jp(get("deploy", "handbook", ns), "status.readyReplicas") == 3, 30)
c.check("handbook runs 3 replicas with Service port 8080",
        ready and hv.get("replicaCount") == 3 and jp(get("svc", "handbook", ns), "spec.ports.0.port") == 8080,
        f"values: {hv}, ready replicas: {jp(get('deploy', 'handbook', ns), 'status.readyReplicas', 0)}" if book else "no release handbook", weight=2)

# 2. the release with the old image
av = (helm("get", "values", "returns", "-a") or {}) if ret else {}
tag = jp(av, "image.tag")
upgraded = tag == "1.27-alpine"
c.check("returns uses image.tag 1.27-alpine", upgraded and ret.get("status") == "deployed",
        f"image.tag={tag}, status={ret.get('status')}", weight=2)
c.check("returns is still on chart version 1.0.0", upgraded and ret.get("chart") == "webapp-1.0.0",
        f"chart={ret.get('chart')}" if upgraded else "checked once the image tag is changed")
kept = av.get("replicaCount") == 2 and av.get("podLabels") == {"desk": "returns"} \
    and av.get("service") == {"type": "ClusterIP", "port": 80} and jp(av, "image.repository") == "nginx" and not av.get("resources")
c.check("returns kept its other values", upgraded and kept,
        f"replicaCount={av.get('replicaCount')}, podLabels={av.get('podLabels')}" if upgraded else "checked once the image tag is changed", weight=2)
running = upgraded and wait_until(lambda: deploy_ready(ns, "returns") and jp(container(get("deploy", "returns", ns)), "image") == "nginx:1.27-alpine", 30)
c.check("the Deployment returns is ready with the new image", running,
        f"image={jp(container(get('deploy', 'returns', ns)), 'image')}" if upgraded else "checked once the image tag is changed")

# 3. manifest
want = lines(helm("get", "manifest", "catalog", raw=True))
have = lines(read("catalog-manifest.yaml"))
c.check("catalog-manifest.yaml holds the manifest of catalog", bool(want) and have == want,
        "the file differs from what Helm rendered for catalog" if have else "catalog-manifest.yaml is missing or empty", weight=2)

worked = bool(book) or upgraded or (bool(want) and have == want)
same = [n for n in ("catalog", "loans") if str(rel.get(n, {}).get("revision")) == "1"]
c.check("catalog and loans are unchanged", worked and len(same) == 2,
        f"still at revision 1: {same}" if worked else "checked once one of the tasks is done")
c.done()
