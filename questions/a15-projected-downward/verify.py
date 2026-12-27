from kcheck import *
c = Checker()


def diff(*fields):  # (label, found, wanted) -> text naming only the wrong fields
    return ", ".join(f"{k}={g!r} (want {w!r})" for k, g, w in fields if g != w)
def volume_list(vols):
    return str([f"{v.get('name')} ({', '.join(k for k in v if k != 'name')})" for v in vols])[:100]


def item_problems(item):
    if not item:
        return "secret source has no items entry for key password"
    mode = item.get("mode")
    return diff(("path", item.get("path"), "creds/password"),
                ("mode", oct(mode) if isinstance(mode, int) else mode, "0o400"))


ns = "a15-proj"
banner = read("banner.txt") or ""
cm = get("configmap", "app-cfg", ns)
data = jp(cm, "data", {}) or {}
c.check("ConfigMap app-cfg has LOG_LEVEL=debug", data.get("LOG_LEVEL") == "debug", "ConfigMap app-cfg not found" if cm is None else f"LOG_LEVEL={data.get('LOG_LEVEL')!r} (want 'debug'); keys={list(data)[:6]}")
c.check("ConfigMap key banner.txt matches the file", banner != "" and data.get("banner.txt", "").strip() == banner.strip(),
        "banner.txt in the course folder is missing or empty" if not banner else ("key banner.txt content differs from the file" if "banner.txt" in data else f"no banner.txt key; keys={list(data)[:6]}"))
sd = secret_data(ns, "db-cred")
c.check("Secret db-cred has username=app and password=S3cr3t-pw", sd.get("username") == "app" and sd.get("password") == "S3cr3t-pw",
        diff(("username", sd.get("username"), "app"), ("password", sd.get("password"), "S3cr3t-pw"))[:200])
f = read("password.txt")
c.check("password.txt holds the decoded password", f is not None and f.strip() == "S3cr3t-pw", "password.txt is missing" if f is None else f"password.txt={f.strip()[:60]!r} (want the decoded value, not base64)")
pod = get("pod", "viewer", ns)
c.check("Pod viewer exists with labels app=viewer, tier=ui",
        pod is not None and jp(pod, "metadata.labels.app") == "viewer" and jp(pod, "metadata.labels.tier") == "ui",
        "Pod viewer not found" if pod is None else diff(("label app", jp(pod, "metadata.labels.app"), "viewer"), ("label tier", jp(pod, "metadata.labels.tier"), "ui")))
ct = container(pod) or {}
vols = [v for v in (jp(pod, "spec.volumes", []) or []) if not v.get("name", "").startswith("kube-api-access")]
proj = vols[0].get("projected") if len(vols) == 1 else None
c.check("exactly one volume, type projected, named bundle", proj is not None and vols[0].get("name") == "bundle",
        f"volumes: {volume_list(vols)} (want one projected volume named bundle)", weight=2)
srcs = (proj or {}).get("sources", [])
kinds = sorted(k for s in srcs for k in s)
c.check("projected volume combines configMap + secret + downwardAPI", kinds == ["configMap", "downwardAPI", "secret"], f"projected sources={kinds} (want configMap, downwardAPI, secret)", weight=2)
sec = next((s["secret"] for s in srcs if "secret" in s), {})
item = next((i for i in sec.get("items", []) if i.get("key") == "password"), {})
c.check("secret item password -> creds/password, mode 0400", item.get("path") == "creds/password" and item.get("mode") == 0o400,
        item_problems(item), weight=2)
m = next((m for m in ct.get("volumeMounts", []) or [] if m.get("name") == "bundle"), {})
c.check("mounted read-only at /etc/bundle", m.get("mountPath") == "/etc/bundle" and m.get("readOnly") is True, diff(("mountPath", m.get("mountPath"), "/etc/bundle"), ("readOnly", m.get("readOnly"), True)) if m else "no volumeMount for volume bundle")
ok = wait_until(lambda: is_ready(get("pod", "viewer", ns)), 40)
c.check("Pod is Running and Ready", ok, "Pod viewer was not Ready within 40s")
if ok:
    rc, out = exec_(ns, "viewer", ["cat", "/etc/bundle/creds/password"])
    c.check("creds/password readable with the secret value", out.strip() == "S3cr3t-pw", f"/etc/bundle/creds/password gave {out.strip()[:80]!r} (want the secret password)")
    rc, out = exec_(ns, "viewer", ["stat", "-L", "-c", "%a", "/etc/bundle/creds/password"])
    c.check("file mode on disk is 400", out.strip() == "400", f"file mode={out.strip()[:40]!r} (want '400')")
    rc, out = exec_(ns, "viewer", ["cat", "/etc/bundle/labels"])
    c.check("labels file lists app and tier", 'app="viewer"' in out and 'tier="ui"' in out, f"/etc/bundle/labels={out.strip()[:80]!r} (want app=\"viewer\" and tier=\"ui\")")
    rc, out = exec_(ns, "viewer", ["cat", "/etc/bundle/banner.txt"])
    c.check("banner.txt delivered from the ConfigMap", banner.strip() != "" and out.strip() == banner.strip(), f"/etc/bundle/banner.txt={out.strip()[:80]!r} (want the content of banner.txt)")
    rc, env = exec_(ns, "viewer", ["env"])
    kv = dict(l.split("=", 1) for l in env.splitlines() if "=" in l)
    pod = get("pod", "viewer", ns)
    c.check("env LOG_LEVEL=debug", kv.get("LOG_LEVEL") == "debug", f"env LOG_LEVEL={kv.get('LOG_LEVEL')!r} (want 'debug')")
    c.check("env POD_IP and NODE from the Downward API",
            kv.get("POD_IP") == jp(pod, "status.podIP") and kv.get("NODE") == jp(pod, "spec.nodeName") and kv.get("NODE"),
            f"POD_IP={kv.get('POD_IP')!r} (want {jp(pod,'status.podIP')!r}), NODE={kv.get('NODE')!r} (want {jp(pod,'spec.nodeName')!r})", weight=2)
else:
    for n in ["creds/password readable with the secret value", "file mode on disk is 400", "labels file lists app and tier",
              "banner.txt delivered from the ConfigMap", "env LOG_LEVEL=debug", "env POD_IP and NODE from the Downward API"]:
        c.check(n, False, "Pod not running")
c.done()
