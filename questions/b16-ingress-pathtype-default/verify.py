from kcheck import *
c = Checker()


def wrong(*rows, other=""):
    """Grader message from (field, found, wanted) rows, naming only the mismatches."""
    return ", ".join(f"{f}={g!r} (want {w!r})" for f, g, w in rows if g != w) or other

ns = "b16-edge"

sec = get("secret", "portal-tls", ns)
td = secret_data(ns, "portal-tls")
c.check("Secret portal-tls is type kubernetes.io/tls with the supplied cert",
        jp(sec, "type") == "kubernetes.io/tls" and td.get("tls.crt", "").strip() == (read("tls.crt") or "x").strip(),
        "Secret portal-tls not found in b16-edge" if sec is None else wrong(("type", jp(sec,'type'), "kubernetes.io/tls"), ("tls.crt matches supplied file", td.get("tls.crt", "").strip() == (read("tls.crt") or "x").strip(), True)))

ing = get("ingress", "portal", ns)
c.check("Ingress portal exists with ingressClassName b16-nginx", jp(ing, "spec.ingressClassName") == "b16-nginx",
        "Ingress portal not found in b16-edge" if ing is None else f"ingressClassName={jp(ing,'spec.ingressClassName')!r} (want 'b16-nginx')")


def be(b):
    s = jp(b, "service", {}) or {}
    return s.get("name"), jp(s, "port.number")


c.check("defaultBackend is Service fallback:80", be(jp(ing, "spec.defaultBackend", {})) == ("fallback", 80),
        f"defaultBackend (service, port)={be(jp(ing,'spec.defaultBackend',{}))} (want ('fallback', 80))", weight=1)
rules = {r.get("host"): r for r in (jp(ing, "spec.rules", []) or [])}
api = {p.get("path"): p for p in (jp(rules.get("api.example.test"), "http.paths", []) or [])}
v1, hl = api.get("/v1"), api.get("/health")
c.check("api.example.test /v1 is Prefix -> api-v1:80",
        v1 is not None and v1.get("pathType") == "Prefix" and be(v1.get("backend")) == ("api-v1", 80), f"no /v1 path for api.example.test; paths={list(api)}, hosts={list(rules)}"[:200] if v1 is None else wrong(("pathType", v1.get("pathType"), "Prefix"), ("backend (service, port)", be(v1.get("backend")), ("api-v1", 80))), weight=2)
c.check("api.example.test /health is Exact -> health:80",
        hl is not None and hl.get("pathType") == "Exact" and be(hl.get("backend")) == ("health", 80), f"no /health path for api.example.test; paths={list(api)}, hosts={list(rules)}"[:200] if hl is None else wrong(("pathType", hl.get("pathType"), "Exact"), ("backend (service, port)", be(hl.get("backend")), ("health", 80))), weight=2)
wp = (jp(rules.get("*.example.test"), "http.paths", []) or [None])
w = wp[0] if len(wp) == 1 else None
c.check("host *.example.test: single path / Prefix -> wild:80",
        w is not None and w.get("path") == "/" and w.get("pathType") == "Prefix" and be(w.get("backend")) == ("wild", 80),
        f"*.example.test has {len([x for x in wp if x])} paths (want exactly one); hosts={list(rules)}"[:200] if w is None else wrong(("path", w.get("path"), "/"), ("pathType", w.get("pathType"), "Prefix"), ("backend (service, port)", be(w.get("backend")), ("wild", 80))), weight=2)
tls = jp(ing, "spec.tls", []) or []
c.check("tls: host api.example.test with secret portal-tls",
        any("api.example.test" in (t.get("hosts") or []) and t.get("secretName") == "portal-tls" for t in tls), f"tls (hosts, secretName)={[(t.get('hosts'), t.get('secretName')) for t in tls]} (want api.example.test with portal-tls)"[:200])

d = yaml_doc("portal.yaml", "Ingress")
c.check("portal.yaml is the Ingress manifest for portal",
        d is not None and jp(d, "metadata.name") == "portal" and jp(d, "spec.ingressClassName") == "b16-nginx"
        and bool(jp(d, "spec.defaultBackend")), "portal.yaml missing, invalid or not an Ingress" if d is None else wrong(("metadata.name", jp(d, "metadata.name"), "portal"), ("ingressClassName", jp(d, "spec.ingressClassName"), "b16-nginx"), ("has defaultBackend", bool(jp(d, "spec.defaultBackend")), True)))
c.check("pathtype.txt says Prefix", (read("pathtype.txt") or "").strip() == "Prefix", f"pathtype.txt={(read('pathtype.txt') or '')[:60]!r} (want 'Prefix')")
c.done()
