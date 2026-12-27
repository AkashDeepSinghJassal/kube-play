from kcheck import *
c = Checker()


def qdiff(found, *wanted):  # (key, wanted quantity) -> text naming only the wrong keys
    bad = []
    for key, want in wanted:
        try:
            same = q(found.get(key)) == q(want)
        except ValueError:
            same = False
        if not same:
            bad.append(f"{key}={found.get(key)!r} (want {want})")
    return ", ".join(bad)


def auth_problems(cfg):
    if not cfg:
        return "no auths entry for registry.example.com in the secret"
    want = (("username", "deploy"), ("password", "S3cr3t-pull"), ("email", "deploy@example.com"))
    return ", ".join(f"{k}={cfg.get(k)!r} (want {w!r})" for k, w in want if cfg.get(k) != w)[:200]


ns = "a16-quota"


def q(v):  # normalise quantity to a comparable string via millis/bytes
    s = str(v)
    for suf, m in (("Mi", 1024**2), ("Gi", 1024**3), ("Ki", 1024)):
        if s.endswith(suf):
            return int(float(s[:-2]) * m)
    if s.endswith("m"):
        return int(s[:-1])
    try:
        n = float(s)
        return int(n) if n >= 1e6 else int(n * 1000)  # plain bytes, or whole cpu -> millicores
    except ValueError:
        return s


lr = get("limitrange", "defaults", ns)
c.check("LimitRange defaults exists", lr is not None, "not found")
cl = next((l for l in jp(lr, "spec.limits", []) or [] if l.get("type") == "Container"), {})
dr, dl = cl.get("defaultRequest") or {}, cl.get("default") or {}
c.check("defaultRequest cpu 50m, memory 32Mi", q(dr.get("cpu")) == 50 and q(dr.get("memory")) == 32 * 1024**2, "defaultRequest: " + qdiff(dr, ("cpu", "50m"), ("memory", "32Mi")), weight=2)
c.check("default limit cpu 100m, memory 64Mi", q(dl.get("cpu")) == 100 and q(dl.get("memory")) == 64 * 1024**2, "default (limit): " + qdiff(dl, ("cpu", "100m"), ("memory", "64Mi")), weight=2)

rq = get("resourcequota", "cap", ns)
c.check("ResourceQuota cap exists", rq is not None, "not found")
h = jp(rq, "spec.hard", {}) or {}
c.check("quota pods=4", str(h.get("pods")) == "4", f"spec.hard.pods={h.get('pods')!r} (want '4')")
c.check("quota requests cpu 400m / memory 256Mi", q(h.get("requests.cpu")) == 400 and q(h.get("requests.memory")) == 256 * 1024**2, "spec.hard: " + qdiff(h, ("requests.cpu", "400m"), ("requests.memory", "256Mi")), weight=2)
c.check("quota limits cpu 800m / memory 512Mi", q(h.get("limits.cpu")) == 800 and q(h.get("limits.memory")) == 512 * 1024**2, "spec.hard: " + qdiff(h, ("limits.cpu", "800m"), ("limits.memory", "512Mi")), weight=2)

d = get("deploy", "hungry", ns)
c.check("Deployment hungry has 3 replicas", jp(d, "spec.replicas") == 3, f"hungry spec.replicas={jp(d,'spec.replicas')} (want 3)")
wait_until(lambda: deploy_ready(ns, "hungry") and len(pods_of(ns, "app=hungry")) == 3, 60)
pods = pods_of(ns, "app=hungry")
c.check("3 pods Running and Ready", len(pods) == 3 and all(is_ready(p) for p in pods), f"{len(pods)} app=hungry Pods (want 3); not Ready: {[p['metadata']['name'] for p in pods if not is_ready(p)][:4]}", weight=2)


def has_defaults(p):
    r = jp(container(p), "resources", {}) or {}
    rq_, lm = r.get("requests") or {}, r.get("limits") or {}
    return (q(rq_.get("cpu")) == 50 and q(rq_.get("memory")) == 32 * 1024**2
            and q(lm.get("cpu")) == 100 and q(lm.get("memory")) == 64 * 1024**2)


bad = [p["metadata"]["name"] for p in pods if not has_defaults(p)]
c.check("every pod carries the injected default requests/limits", pods and not bad, f"pods without the default requests/limits: {bad[:4]}" if pods else "no app=hungry Pods found", weight=3)

sec = get("secret", "regcred", ns)
c.check("Secret regcred exists, type kubernetes.io/dockerconfigjson", jp(sec, "type") == "kubernetes.io/dockerconfigjson", "Secret regcred not found" if sec is None else f"type={jp(sec,'type')!r} (want 'kubernetes.io/dockerconfigjson')", weight=2)
try:
    cfg = json.loads(secret_data(ns, "regcred").get(".dockerconfigjson", "{}"))["auths"]["registry.example.com"]
    ok = cfg.get("username") == "deploy" and cfg.get("password") == "S3cr3t-pull" and cfg.get("email") == "deploy@example.com"
except Exception:
    ok, cfg = False, None
c.check("regcred holds registry.example.com / deploy / password / email", ok, auth_problems(cfg), weight=2)
sa = get("sa", "default", ns)
c.check("ServiceAccount default lists regcred in imagePullSecrets", "regcred" in [s.get("name") for s in jp(sa, "imagePullSecrets", []) or []], f"ServiceAccount default imagePullSecrets={[s.get('name') for s in jp(sa,'imagePullSecrets',[]) or []]} (want regcred)", weight=2)
c.check("Deployment itself not edited to carry imagePullSecrets", not jp(pod_spec(d), "imagePullSecrets"), "imagePullSecrets set on Deployment; use the ServiceAccount")
c.done()
