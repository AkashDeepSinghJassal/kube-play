from kcheck import *
c = Checker()


def wrong(*rows, other=""):
    """Grader message from (field, found, wanted) rows, naming only the mismatches."""
    return ", ".join(f"{f}={g!r} (want {w!r})" for f, g, w in rows if g != w) or other

ns = "b10-tokens"
SA_DIR = "/var/run/secrets/kubernetes.io/serviceaccount"


def api_vol(p):
    """Auto-injected API token volumes (kube-api-access-*)."""
    spec = pod_spec(p) if p else {}
    return [v["name"] for v in spec.get("volumes", []) or [] if v["name"].startswith("kube-api-access")]


def default_mount(p):
    return any(m.get("mountPath") == SA_DIR for ct in pod_spec(p).get("containers", []) for m in ct.get("volumeMounts", []) or [])


def running(name):
    return wait_until(lambda: jp(get("pod", name, ns), "status.phase") == "Running", 40)


sa = get("sa", "reader", ns)
c.check("ServiceAccount reader has automountServiceAccountToken: false",
        sa is not None and sa.get("automountServiceAccountToken") is False, "ServiceAccount reader not found" if sa is None else f"automountServiceAccountToken={jp(sa, 'automountServiceAccountToken')} (want false)", weight=2)

off = get("pod", "p-off", ns)
c.check("Pod p-off (nginx:1.27-alpine, SA reader) has no API token volume",
        off is not None and jp(container(off), "image") == "nginx:1.27-alpine" and pod_spec(off).get("serviceAccountName") == "reader"
        and not default_mount(off) and not api_vol(off), "Pod p-off not found" if off is None else wrong(("image", jp(container(off), "image"), "nginx:1.27-alpine"), ("serviceAccountName", pod_spec(off).get("serviceAccountName"), "reader"), ("token mounted at the default path", default_mount(off), False), ("kube-api-access volumes", api_vol(off), [])), weight=2)
if off and running("p-off"):
    rc, out = exec_(ns, "p-off", ["ls", SA_DIR])
    c.check("p-off really has no token files", rc != 0, f"ls succeeded: {out.strip()}")
else:
    c.check("p-off really has no token files", False, "p-off is not running")

on = get("pod", "p-on", ns)
c.check("Pod p-on overrides at Pod level (automountServiceAccountToken: true)",
        on is not None and jp(on, "spec.automountServiceAccountToken") is True and pod_spec(on).get("serviceAccountName") == "reader",
        "Pod p-on not found" if on is None else wrong(("spec.automountServiceAccountToken", jp(on, "spec.automountServiceAccountToken"), True), ("serviceAccountName", pod_spec(on).get("serviceAccountName"), "reader")), weight=2)
if on and running("p-on"):
    rc, out = exec_(ns, "p-on", ["ls", SA_DIR])
    c.check("p-on has the token mounted", rc == 0 and "token" in out, f"out={out.strip()[:80]}")
else:
    c.check("p-on has the token mounted", False, "p-on is not running")

pr = get("pod", "p-proj", ns)
vols = pod_spec(pr).get("volumes", []) if pr else []
srcs = [(v["name"], s["serviceAccountToken"]) for v in vols for s in jp(v, "projected.sources", []) or [] if "serviceAccountToken" in s]
tok = next((t for n, t in srcs if not n.startswith("kube-api-access")), {})
vname = next((n for n, t in srcs if not n.startswith("kube-api-access")), None)
c.check("Pod p-proj (busybox:1.36, SA reader) has projected token audience vault, 3600s, path token",
        pr is not None and jp(container(pr), "image") == "busybox:1.36" and tok.get("audience") == "vault"
        and tok.get("expirationSeconds") == 3600 and tok.get("path") == "token", "Pod p-proj not found" if pr is None else "no projected serviceAccountToken volume" if not tok else wrong(("image", jp(container(pr), "image"), "busybox:1.36"), ("audience", tok.get("audience"), "vault"), ("expirationSeconds", tok.get("expirationSeconds"), 3600), ("path", tok.get("path"), "token")), weight=3)
mnt = [m for ct in pod_spec(pr).get("containers", []) for m in ct.get("volumeMounts", []) or [] if m.get("name") == vname] if pr else []
c.check("projected token mounted at /var/run/secrets/vault", any(m["mountPath"] == "/var/run/secrets/vault" for m in mnt), f"projected token mountPaths={[m.get('mountPath') for m in mnt]} (want /var/run/secrets/vault)")
c.check("p-proj has no default API token volume and automount false",
        pr is not None and not api_vol(pr) and jp(pr, "spec.automountServiceAccountToken") is False, "Pod p-proj not found" if pr is None else wrong(("kube-api-access volumes", api_vol(pr), []), ("spec.automountServiceAccountToken", jp(pr, "spec.automountServiceAccountToken"), False)))
if pr and running("p-proj"):
    rc, out = exec_(ns, "p-proj", ["ls", "/var/run/secrets/vault"])
    c.check("p-proj can read /var/run/secrets/vault/token", rc == 0 and "token" in out, f"out={out.strip()[:80]}")
else:
    c.check("p-proj can read /var/run/secrets/vault/token", False, "p-proj is not running")

lg = get("pod", "legacy", ns)
c.check("Pod legacy was recreated without an API token (SA reader, running)",
        lg is not None and pod_spec(lg).get("serviceAccountName") == "reader" and not api_vol(lg) and not default_mount(lg)
        and bool(running("legacy")), "Pod legacy not found" if lg is None else wrong(("serviceAccountName", pod_spec(lg).get("serviceAccountName"), "reader"), ("kube-api-access volumes", api_vol(lg), []), ("token mounted at the default path", default_mount(lg), False), other="Pod legacy is not Running"), weight=3)
c.done()
