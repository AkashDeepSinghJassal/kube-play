from kcheck import *
c = Checker()


def diff(*fields):  # (label, found, wanted) -> text naming only the wrong fields
    return ", ".join(f"{k}={g!r} (want {w!r})" for k, g, w in fields if g != w)
def conf_mount(cm, vols):
    if not cm:
        return "nothing mounted at /etc/nginx/nginx.conf"
    return diff(("subPath", cm.get("subPath"), "nginx.conf"),
                ("volume configMap.name", jp(vols.get(cm.get("name"), {}), "configMap.name"), "nginx-conf"))


ns = "a13-lock"
d = get("deploy", "locked", ns)
c.check("Deployment locked exists", d is not None, "not found")
ps = pod_spec(d) if d else {}
ct = container(d, "web") or {}
psc, csc = ps.get("securityContext") or {}, ct.get("securityContext") or {}


def either(key):
    return csc.get(key, psc.get(key))


c.check("runAsUser 101", either("runAsUser") == 101, f"runAsUser={either('runAsUser')!r} (want 101)")
c.check("runAsNonRoot true", either("runAsNonRoot") is True, f"runAsNonRoot={either('runAsNonRoot')!r} (want True)")
c.check("fsGroup 2000 (Pod level)", psc.get("fsGroup") == 2000, f"Pod securityContext.fsGroup={psc.get('fsGroup')!r} (want 2000)")
sc = (csc.get("seccompProfile") or psc.get("seccompProfile") or {}).get("type")
c.check("seccomp RuntimeDefault", sc == "RuntimeDefault", f"seccompProfile.type={sc!r} (want 'RuntimeDefault')")
c.check("readOnlyRootFilesystem true", csc.get("readOnlyRootFilesystem") is True, f"container readOnlyRootFilesystem={csc.get('readOnlyRootFilesystem')!r} (want True)", weight=2)
c.check("allowPrivilegeEscalation false", csc.get("allowPrivilegeEscalation") is False, f"container allowPrivilegeEscalation={csc.get('allowPrivilegeEscalation')!r} (want False)")
c.check("capabilities drop ALL", "ALL" in (jp(csc, "capabilities.drop", []) or []), f"container capabilities.drop={jp(csc,'capabilities.drop')} (want ['ALL'])")
mounts = {m.get("mountPath"): m for m in ct.get("volumeMounts", []) or []}
vols = {v["name"]: v for v in ps.get("volumes", []) or []}
cm = mounts.get("/etc/nginx/nginx.conf") or {}
c.check("nginx-conf mounted at /etc/nginx/nginx.conf via subPath",
        cm.get("subPath") == "nginx.conf" and jp(vols.get(cm.get("name"), {}), "configMap.name") == "nginx-conf",
        conf_mount(cm, vols), weight=2)
tm = mounts.get("/tmp") or {}
c.check("emptyDir mounted at /tmp", "emptyDir" in vols.get(tm.get("name"), {}), f"volume {tm.get('name')!r} at /tmp is not an emptyDir" if tm else "nothing mounted at /tmp")
c.check("containerPort 8080", any(p.get("containerPort") == 8080 for p in ct.get("ports", []) or []), f"containerPorts={[p.get('containerPort') for p in ct.get('ports', []) or []]} (want 8080)")
ok = wait_until(lambda: deploy_ready(ns, "locked"), 60)
c.check("Deployment rolled out and Ready", ok, "not Ready: check kubectl logs", weight=2)
pods = [p for p in pods_of(ns, "app=locked") if is_ready(p)]
if pods:
    ip = jp(pods[0], "status.podIP")
    good, body = curl(f"http://{ip}:8080/")
    c.check("answers 'locked ok' on 8080", good and "locked ok" in body, f"GET :8080 succeeded={good}, body={body[:80]!r} (want 'locked ok')", weight=2)
    rc, out = exec_(ns, pods[0]["metadata"]["name"], ["id", "-u"])
    c.check("process runs as uid 101", out.strip() == "101", f"id -u={out.strip()[:40]!r} (want '101')")
    rc, out = exec_(ns, pods[0]["metadata"]["name"], ["touch", "/etc/probe-write"])
    c.check("root filesystem is read-only", rc != 0, "touch /etc/probe-write succeeded (want a read-only file system error)")
else:
    for n in ["answers 'locked ok' on 8080", "process runs as uid 101", "root filesystem is read-only"]:
        c.check(n, False, "no Ready pod")
c.done()
