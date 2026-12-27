from kcheck import *
c = Checker()


def wrong(*rows, other=""):
    """Grader message from (field, found, wanted) rows, naming only the mismatches."""
    return ", ".join(f"{f}={g!r} (want {w!r})" for f, g, w in rows if g != w) or other

ns = "b09-secrets"

tls = get("secret", "web-tls", ns)
td = secret_data(ns, "web-tls")
c.check("Secret web-tls is type kubernetes.io/tls with the supplied cert and key",
        jp(tls, "type") == "kubernetes.io/tls"
        and td.get("tls.crt", "").strip() == (read("tls.crt") or "x").strip()
        and td.get("tls.key", "").strip() == (read("tls.key") or "x").strip(),
        "Secret web-tls not found" if tls is None else wrong(("type", jp(tls,'type'), "kubernetes.io/tls"), ("tls.crt matches supplied file", td.get("tls.crt", "").strip() == (read("tls.crt") or "x").strip(), True), ("tls.key matches supplied file", td.get("tls.key", "").strip() == (read("tls.key") or "x").strip(), True)), weight=1)

rc = get("secret", "regcred", ns)
cfg = {}
try:
    cfg = json.loads(secret_data(ns, "regcred").get(".dockerconfigjson", "{}"))
except Exception:
    pass
ent = (cfg.get("auths") or {}).get("registry.example.test") or {}
c.check("Secret regcred is dockerconfigjson for registry.example.test (ci / s3cret / ci@example.test)",
        jp(rc, "type") == "kubernetes.io/dockerconfigjson" and ent.get("username") == "ci"
        and ent.get("password") == "s3cret" and ent.get("email") == "ci@example.test",
        "Secret regcred not found" if rc is None else f"type={jp(rc,'type')!r}, no auths entry for registry.example.test (found {list(cfg.get('auths') or {})})"[:200] if not ent else wrong(("type", jp(rc,'type'), "kubernetes.io/dockerconfigjson"), ("username", jp(ent, "username"), "ci"), ("password", jp(ent, "password"), "s3cret"), ("email", jp(ent, "email"), "ci@example.test")), weight=1)

dd = secret_data(ns, "db")
c.check("Secret db is Opaque with user=admin and pass=hunter2",
        jp(get("secret", "db", ns), "type") == "Opaque" and dd.get("user") == "admin" and dd.get("pass") == "hunter2",
        wrong(("user", dd.get("user"), "admin"), ("pass", dd.get("pass"), "hunter2"), other="user and pass are right, but type is not Opaque") if dd else "Secret db not found or has no data", weight=1)

p = get("pod", "app", ns)
ct = container(p) or {}
c.check("Pod app runs busybox:1.36 and uses regcred as image pull secret",
        ct.get("image") == "busybox:1.36" and any(s.get("name") == "regcred" for s in (jp(p, "spec.imagePullSecrets", []) or [])),
        "Pod app not found" if p is None else wrong(("image", ct.get("image"), "busybox:1.36"), ("imagePullSecrets include regcred", any(s.get("name") == "regcred" for s in (jp(p, "spec.imagePullSecrets", []) or [])), True)))
ef = ct.get("envFrom") or []
c.check("envFrom references Secret db with prefix DB_",
        any(e.get("prefix") == "DB_" and jp(e, "secretRef.name") == "db" for e in ef), f"envFrom={ef} (want secretRef db with prefix DB_)"[:200])
vol = next((v for v in (jp(p, "spec.volumes", []) or []) if jp(v, "secret.secretName") == "web-tls"), None)
mnt = next((m for m in (ct.get("volumeMounts") or []) if vol and m.get("name") == vol["name"]), None)
mode = jp(vol, "secret.defaultMode")
c.check("web-tls mounted at /tls, readOnly, defaultMode 0400",
        mnt is not None and mnt.get("mountPath") == "/tls" and mnt.get("readOnly") is True and mode == 0o400,
        "no volume for Secret web-tls in Pod app" if vol is None else "the web-tls volume is not mounted in the container" if mnt is None else wrong(("mountPath", mnt.get("mountPath"), "/tls"), ("readOnly", mnt.get("readOnly"), True), ("defaultMode", oct(mode) if isinstance(mode, int) else mode, "0o400")), weight=2)

up = bool(wait_until(lambda: is_ready(get("pod", "app", ns)), 40)) if p else False
rc2, out = exec_(ns, "app", ["printenv", "DB_pass", "DB_user"]) if up else (1, "")
c.check("Pod is Running and DB_pass / DB_user are set inside it", up and out.split() == ["hunter2", "admin"], f"DB_pass, DB_user in the Pod={out.strip()[:80]!r} (want hunter2, admin)" if up else "Pod app is not Ready")
c.check("pass.txt contains hunter2", (read("pass.txt") or "").strip() == "hunter2", f"pass.txt={(read('pass.txt') or '')[:80]!r} (want 'hunter2'; '' means missing or empty)")
c.done()
