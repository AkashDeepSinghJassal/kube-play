import subprocess
from kcheck import *
c = Checker()


def diff(*fields):  # (label, found, wanted) -> text naming only the wrong fields
    return ", ".join(f"{k}={g!r} (want {w!r})" for k, g, w in fields if g != w)


ns = "a07-kust-prod"

# base untouched: same fingerprint as the one saved by setup
want = ((read(".base.sha") or "").split() or [""])[0]
p = subprocess.run(["bash", "-c", "cd base && find . -type f | sort | xargs shasum -a 256 | shasum -a 256"],
                   capture_output=True, text=True, cwd=str(COURSE))
got = p.stdout.split()[0] if p.stdout.split() else ""
c.check("base directory unmodified", bool(want) and got == want, "files in base/ were changed, added or removed", weight=2)

kz = read("overlays/prod/kustomization.yaml") or ""
c.check("overlay kustomization.yaml exists and references ../../base", "../../base" in kz or "../../base/" in kz, "overlays/prod/kustomization.yaml does not reference ../../base" if kz else "overlays/prod/kustomization.yaml is missing or empty")
rc, out, err = kubectl("kustomize", str(course("overlays/prod")))
c.check("overlay renders with kubectl kustomize", rc == 0 and "kind: Deployment" in out, err.strip()[:150] if rc != 0 else "kubectl kustomize output contains no Deployment", weight=2)

d = get("deploy", "prod-web", ns)
c.check("Deployment prod-web in a07-kust-prod", d is not None, "not found")
c.check("Service prod-web in a07-kust-prod", get("svc", "prod-web", ns) is not None, "not found")
c.check("unprefixed Deployment web not applied", get("deploy", "web", ns) is None and get("deploy", "web", "default") is None, "a Deployment named 'web' (no prod- prefix) exists in a07-kust-prod or default")
c.check("3 replicas", jp(d, "spec.replicas") == 3, f"spec.replicas={jp(d,'spec.replicas')} (want 3)")
ct = container(d, "web")
c.check("image nginx:1.27-alpine", jp(ct, "image") == "nginx:1.27-alpine", f"container web image={jp(ct,'image')!r} (want 'nginx:1.27-alpine')", weight=2)
rq = jp(ct, "resources.requests", {}) or {}
c.check("requests cpu 50m, memory 32Mi", rq.get("cpu") == "50m" and rq.get("memory") == "32Mi", f"container web resources.requests={rq} (want cpu 50m, memory 32Mi)", weight=2)
c.check("label env=prod on Deployment and Service",
        jp(d, "metadata.labels.env") == "prod" and jp(get("svc", "prod-web", ns), "metadata.labels.env") == "prod", f"Deployment metadata.labels.env={jp(d,'metadata.labels.env')!r} (want 'prod')" if jp(d, "metadata.labels.env") != "prod" else "Service prod-web metadata.labels.env is not 'prod'")
c.check("label env=prod on Pod template", jp(d, "spec.template.metadata.labels.env") == "prod", f"spec.template.metadata.labels.env={jp(d,'spec.template.metadata.labels.env')!r} (want 'prod')")
c.check("Deployment prod-web rolled out (3 ready)", wait_until(lambda: deploy_ready(ns, "prod-web"), 60), "prod-web did not have 3 updated, ready replicas within 60s")
c.check("3 Pods labelled app=web,env=prod", len(items("pods", ns, "env=prod,app=web")) == 3, "the number of Pods labelled app=web,env=prod is not 3")

def multi_docs(rel):
    # kcheck.yaml_docs cannot read multi-document files (kubectl prints concatenated JSON), so decode them here
    f = course(rel)
    if not f.exists():
        return []
    rc, out, _ = kubectl("create", "--dry-run=client", "-o", "json", "-f", str(f), "--validate=false")
    res, dec, i = [], json.JSONDecoder(), 0
    while rc == 0 and i < len(out):
        while i < len(out) and out[i].isspace():
            i += 1
        if i >= len(out):
            break
        o, i = dec.raw_decode(out, i)
        res += o.get("items", [o]) if o.get("kind") == "List" else [o]
    return res
docs = multi_docs("rendered.yaml")
rd = next((x for x in docs if x.get("kind") == "Deployment"), None)
rs = next((x for x in docs if x.get("kind") == "Service"), None)
c.check("rendered.yaml is the rendered output (Deployment + Service, prod- names)",
        rd is not None and rs is not None and jp(rd, "metadata.name") == "prod-web" and jp(rs, "metadata.name") == "prod-web",
        f"found {[(x.get('kind'), jp(x,'metadata.name')) for x in docs][:4]} (want Deployment and Service named prod-web)" if docs else "rendered.yaml is missing, empty or invalid")
c.check("rendered.yaml carries namespace, 3 replicas, image 1.27-alpine",
        jp(rd, "metadata.namespace") == ns and jp(rd, "spec.replicas") == 3 and jp(container(rd), "image") == "nginx:1.27-alpine",
        "rendered.yaml Deployment: " + diff(("namespace", jp(rd, "metadata.namespace"), ns), ("replicas", jp(rd, "spec.replicas"), 3),
             ("image", jp(container(rd), "image"), "nginx:1.27-alpine")), weight=2)
c.done()
