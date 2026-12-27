from kcheck import *
c = Checker()


def wrong(*rows, other=""):
    """Grader message from (field, found, wanted) rows, naming only the mismatches."""
    return ", ".join(f"{f}={g!r} (want {w!r})" for f, g, w in rows if g != w) or other

ns = "b08-site"

v2 = get("configmap", "site-v2", ns)
conf = jp(v2, "data|default.conf", "") or ""
c.check("ConfigMap site-v2 exists and is immutable", v2 is not None and v2.get("immutable") is True,
        "ConfigMap site-v2 not found" if v2 is None else f"site-v2 immutable={v2.get('immutable')} (want true)", weight=2)
c.check("site-v2 default.conf listens on 8080", "listen 8080" in conf and "8081" not in conf, "ConfigMap site-v2 has no key default.conf" if not conf else "default.conf has no 'listen 8080'" if "listen 8080" not in conf else "default.conf still mentions 8081")
f = yaml_doc("site-v2.yaml", "ConfigMap")
c.check("site-v2.yaml is the saved ConfigMap manifest (immutable, name site-v2)",
        bool(f) and jp(f, "metadata.name") == "site-v2" and f.get("immutable") is True, "site-v2.yaml missing, invalid or not a ConfigMap" if not f else wrong(("metadata.name", jp(f, "metadata.name"), "site-v2"), ("immutable", f.get("immutable"), True)))

v1 = get("configmap", "site-v1", ns)
idx = get("configmap", "site-index", ns)
c.check("site-v1 and site-index untouched",
        "listen 8081" in (jp(v1, "data|default.conf", "") or "") and v1.get("immutable") is True
        and jp(idx, "data|index.html", "").strip() == "hello b08", "changed or deleted: " + ", ".join([n for n, bad in (("site-v1 (want listen 8081, immutable)", "listen 8081" not in (jp(v1, "data|default.conf", "") or "") or not jp(v1, "immutable")), ("site-index (want index.html 'hello b08')", (jp(idx, "data|index.html", "") or "").strip() != "hello b08")) if bad]))

d = get("deploy", "site", ns)
spec = pod_spec(d) if d else {}
vols = {v["name"]: v for v in spec.get("volumes", []) or []}
mounts = (container(d, "nginx") or container(d) or {}).get("volumeMounts", []) or []


def mount_for(path):
    for m in mounts:
        if m.get("mountPath") == path:
            return m
    return None


def cm_of(m):
    return jp(vols.get(m["name"] if m else ""), "configMap.name")


mc = mount_for("/etc/nginx/conf.d/default.conf")
c.check("conf mounted from site-v2 at /etc/nginx/conf.d/default.conf with subPath default.conf",
        bool(mc) and mc.get("subPath") == "default.conf" and cm_of(mc) == "site-v2",
        f"no mount at /etc/nginx/conf.d/default.conf; mount paths={[m.get('mountPath') for m in mounts]}"[:200] if not mc else wrong(("subPath", mc.get("subPath"), "default.conf"), ("configMap", cm_of(mc), "site-v2")), weight=2)
mi = mount_for("/usr/share/nginx/html/index.html")
c.check("site-index mounted at /usr/share/nginx/html/index.html with subPath index.html",
        bool(mi) and mi.get("subPath") == "index.html" and cm_of(mi) == "site-index",
        f"no mount at /usr/share/nginx/html/index.html; mount paths={[m.get('mountPath') for m in mounts]}"[:200] if not mi else wrong(("subPath", mi.get("subPath"), "index.html"), ("configMap", cm_of(mi), "site-index")), weight=2)
c.check("no volume still references site-v1", all(jp(v, "configMap.name") != "site-v1" for v in vols.values()),
        f"volumes still using site-v1: {[n for n, v in vols.items() if jp(v, 'configMap.name') == 'site-v1']}")

ok = wait_until(lambda: deploy_ready("b08-site", "site"), 60)
c.check("Deployment site fully rolled out", bool(ok), "Deployment site not found" if d is None else f"not rolled out within 60s; readyReplicas={jp(d,'status.readyReplicas',0)}, updatedReplicas={jp(d,'status.updatedReplicas',0)} of {jp(d,'spec.replicas')} when first read")
res = wait_until(lambda: (lambda r: r if r[0] and "hello b08" in r[1] else None)(curl("http://site.b08-site:8080")), 30)
c.check("curl site:8080 returns hello b08", bool(res), "no response containing 'hello b08' from http://site:8080 within 30s", weight=3)
c.done()
