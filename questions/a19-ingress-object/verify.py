from kcheck import *
import subprocess
c = Checker()


def diff(*fields):  # (label, found, wanted) -> text naming only the wrong fields
    return ", ".join(f"{k}={g!r} (want {w!r})" for k, g, w in fields if g != w)
def path_problems(p, path, svc, num, kind):
    if p is None:
        return f"no path {path} in the rule; paths found: {str(list(paths))[:100]}"
    name, number, port_name = be(p)
    return f"{path}: pathType={p.get('pathType')!r} (want {kind}), backend={name}:{number or port_name} (want {svc}:{num})"


ns = "a19-shop"
ing = get("ingress", "shop", ns)
c.check("Ingress shop exists", ing is not None, "not found")
c.check("ingressClassName a19-nginx", jp(ing, "spec.ingressClassName") == "a19-nginx", f"spec.ingressClassName={jp(ing,'spec.ingressClassName')!r} (want 'a19-nginx')", weight=2)
c.check("rewrite-target annotation is /", jp(ing, "metadata|annotations|nginx.ingress.kubernetes.io/rewrite-target") == "/", f"annotation nginx.ingress.kubernetes.io/rewrite-target={jp(ing,'metadata|annotations|nginx.ingress.kubernetes.io/rewrite-target')!r} (want '/')")
rules = jp(ing, "spec.rules", []) or []
c.check("single rule for host shop.example.test", len(rules) == 1 and rules[0].get("host") == "shop.example.test", f"{len(rules)} rules, hosts={[r.get('host') for r in rules][:4]} (want one rule for shop.example.test)")
paths = {p.get("path"): p for p in jp(rules[0] if rules else {}, "http.paths", []) or []}


def be(p):
    s = jp(p, "backend.service", {}) or {}
    return s.get("name"), jp(s, "port.number"), jp(s, "port.name")


def port_ok(p, svc, num, name):
    n, pn, pname = be(p)
    return n == svc and (pn == num or pname == name)


p1, p2, p3 = paths.get("/"), paths.get("/v2"), paths.get("/status")
c.check("/ -> app-v1:80, Prefix", p1 is not None and p1.get("pathType") == "Prefix" and port_ok(p1, "app-v1", 80, "http"), path_problems(p1, "/", "app-v1", 80, "Prefix"), weight=2)
c.check("/v2 -> app-v2 (8080), Prefix", p2 is not None and p2.get("pathType") == "Prefix" and port_ok(p2, "app-v2", 8080, "web"), path_problems(p2, "/v2", "app-v2", 8080, "Prefix"), weight=2)
c.check("/status -> app-v2 (8080), Exact", p3 is not None and p3.get("pathType") == "Exact" and port_ok(p3, "app-v2", 8080, "web"), path_problems(p3, "/status", "app-v2", 8080, "Exact"), weight=2)
tls = jp(ing, "spec.tls", []) or []
c.check("tls lists shop.example.test with secret shop-tls", any("shop.example.test" in (t.get("hosts") or []) and t.get("secretName") == "shop-tls" for t in tls), f"tls (hosts, secretName)={str([(t.get('hosts'), t.get('secretName')) for t in tls])[:90]} (want shop.example.test with shop-tls)", weight=2)

sec = get("secret", "shop-tls", ns)
c.check("Secret shop-tls has type kubernetes.io/tls", jp(sec, "type") == "kubernetes.io/tls", "Secret shop-tls not found" if sec is None else f"type={jp(sec,'type')!r} (want 'kubernetes.io/tls')", weight=2)
d = secret_data(ns, "shop-tls")
pem = d.get("tls.crt", "")
subj = ""
if pem:
    try:
        subj = subprocess.run(["openssl", "x509", "-noout", "-subject"], input=pem, capture_output=True, text=True, timeout=10).stdout
    except Exception:
        subj = ""
c.check("certificate CN is shop.example.test", "shop.example.test" in subj, f"certificate subject={subj.strip()[:90]!r} (want CN shop.example.test)", weight=2)
c.check("tls.crt and tls.key kept in the course folder", bool(read("tls.crt")) and bool(read("tls.key")), f"missing or empty in the course folder: {[n for n in ('tls.crt', 'tls.key') if not read(n)]}")
for s in ("app-v1", "app-v2"):
    e = get("endpoints", s, ns)
    n = sum(len(x.get("addresses") or []) for x in jp(e, "subsets", []) or [])
    c.check(f"Service {s} has endpoints", n >= 1, f"Service {s} has no ready endpoint addresses")
desc = read("describe.txt") or ""
c.check("describe.txt saved from the finished Ingress, no endpoint errors", "shop.example.test" in desc and "app-v2" in desc and "not found" not in desc, f"describe.txt has shop.example.test={'shop.example.test' in desc}, app-v2={'app-v2' in desc}, 'not found' errors={'not found' in desc}" if desc else "describe.txt is missing or empty")
c.done()
