import re, subprocess
from kcheck import *
c = Checker()


def wrong(*rows, other=""):
    """Grader message from (field, found, wanted) rows, naming only the mismatches."""
    return ", ".join(f"{f}={g!r} (want {w!r})" for f, g, w in rows if g != w) or other

ns = "b04-kust"

want = ((read(".base.sha") or "").split() or [""])[0]
p = subprocess.run(["bash", "-c", "cd base && find . -type f | sort | xargs shasum -a 256 | shasum -a 256"],
                   capture_output=True, text=True, cwd=str(COURSE))
got = p.stdout.split()[0] if p.stdout.split() else ""
c.check("base directory unmodified", bool(want) and got == want, "files in base/ were changed, added or removed")

rc, out, err = kubectl("kustomize", str(course("overlay")))
c.check("overlay renders with kubectl kustomize", rc == 0 and "kind: Deployment" in out, err.strip()[:150] or "rendered output contains no Deployment")
c.check("app.properties contains tier=gold", "tier=gold" in (read("overlay/app.properties") or ""), f"overlay/app.properties={(read('overlay/app.properties') or '')[:80]!r} (want the line tier=gold; '' means missing or empty)")

d = get("deploy", "web", ns)
c.check("Deployment web in b04-kust", d is not None, "Deployment web not found in b04-kust")
ct = container(d, "web")

# generated, hash-suffixed objects that the Deployment really references
env = {e.get("name"): e for e in (jp(ct, "env", []) or [])}
cm_ref = jp(env.get("MODE"), "valueFrom.configMapKeyRef.name")
vols = {v.get("name"): v for v in (jp(pod_spec(d), "volumes", []) or [])}
mnt = next((m for m in (jp(ct, "volumeMounts", []) or []) if m.get("mountPath") == "/etc/app"), None)
vol_cm = jp(vols.get(mnt.get("name") if mnt else None), "configMap.name")
cm = get("cm", vol_cm, ns) if vol_cm else None
c.check("ConfigMap web-cfg-<hash> exists with MODE=prod and app.properties", cm is not None
        and re.fullmatch(r"web-cfg-[a-z0-9]+", vol_cm or "") is not None
        and (cm.get("data") or {}).get("MODE") == "prod" and "tier=gold" in (cm.get("data") or {}).get("app.properties", ""),
        "no ConfigMap volume mounted at /etc/app, so none could be checked" if not vol_cm else f"mounted ConfigMap {vol_cm} does not exist" if cm is None else wrong(("name matches web-cfg-<hash>", bool(re.fullmatch(r"web-cfg-[a-z0-9]+", vol_cm)), True), ("data.MODE", (cm.get("data") or {}).get("MODE"), "prod"), ("app.properties has tier=gold", "tier=gold" in (cm.get("data") or {}).get("app.properties", ""), True)), weight=2)
c.check("env MODE reads key MODE from the hash-suffixed ConfigMap",
        cm_ref == vol_cm and cm is not None and jp(env.get("MODE"), "valueFrom.configMapKeyRef.key") == "MODE",
        "no ConfigMap volume mounted at /etc/app to compare env MODE against" if not vol_cm else f"env MODE configMapKeyRef name={cm_ref!r} key={jp(env.get('MODE'), 'valueFrom.configMapKeyRef.key')!r} (want name={vol_cm!r}, the mounted ConfigMap, and key='MODE')", weight=2)
c.check("ConfigMap mounted at /etc/app", mnt is not None and vol_cm is not None, f"volumeMount paths in container web={[m.get('mountPath') for m in (jp(ct, 'volumeMounts', []) or [])]} (want /etc/app backed by a ConfigMap)"[:200])
secs = [s for s in items("secret", ns) if re.fullmatch(r"web-sec-[a-z0-9]+", s["metadata"]["name"])]
c.check("Secret web-sec-<hash> with token=abc123",
        any(secret_data(ns, s["metadata"]["name"]).get("token") == "abc123" for s in secs), f"no web-sec-<hash> Secret with token=abc123; web-sec secrets found={[s['metadata']['name'] for s in secs]}"[:200], weight=2)
c.check("3 replicas", jp(d, "spec.replicas") == 3, f"replicas={jp(d,'spec.replicas')} (want 3)")
c.check("image nginx:1.27-alpine", jp(ct, "image") == "nginx:1.27-alpine", f"image={jp(ct,'image')!r} (want 'nginx:1.27-alpine' via the images transformer)")
ports = jp(ct, "ports", []) or []
c.check("container port 80 named http", any(p.get("containerPort") == 80 and p.get("name") == "http" for p in ports), f"container ports={[(p.get('containerPort'), p.get('name')) for p in ports]} (want port 80 named 'http')")
c.check("Deployment rolled out (3 ready)", wait_until(lambda: deploy_ready(ns, "web"), 60), "Deployment web not found" if d is None else f"not 3/3 rolled out within 60s; readyReplicas={jp(d,'status.readyReplicas',0)}, updatedReplicas={jp(d,'status.updatedReplicas',0)} when first read", weight=2)

pods = [x for x in pods_of(ns, "app=web") if is_ready(x)]
if pods:
    n = pods[0]["metadata"]["name"]
    rc, o = exec_(ns, n, ["cat", "/etc/app/app.properties"])
    c.check("Pod sees /etc/app/app.properties with tier=gold", rc == 0 and "tier=gold" in o, f"cat /etc/app/app.properties: rc={rc} output={o.strip()[:60]!r} (want tier=gold)")
    rc, o = exec_(ns, n, ["printenv", "MODE"])
    c.check("Pod env MODE=prod", rc == 0 and o.strip() == "prod", f"MODE in the Pod={o.strip()[:60]!r} (want 'prod')")
else:
    c.check("Pod sees /etc/app/app.properties with tier=gold", False, "no ready Pod with label app=web")
    c.check("Pod env MODE=prod", False, "no ready Pod with label app=web")

docs = yaml_docs("rendered.yaml")
rd = next((x for x in docs if x.get("kind") == "Deployment"), None)
kinds = sorted(x.get("kind", "") for x in docs)
c.check("rendered.yaml is the rendered overlay (Deployment, Service, ConfigMap, Secret)",
        kinds == ["ConfigMap", "Deployment", "Secret", "Service"] and jp(rd, "metadata.namespace") == ns
        and jp(rd, "spec.replicas") == 3 and jp(container(rd), "image") == "nginx:1.27-alpine", "rendered.yaml missing, empty or invalid" if not docs else wrong(("kinds", kinds, ["ConfigMap", "Deployment", "Secret", "Service"]), ("namespace", jp(rd, "metadata.namespace"), ns), ("replicas", jp(rd, "spec.replicas"), 3), ("image", jp(container(rd), "image"), "nginx:1.27-alpine")), weight=2)
c.done()
