from kcheck import *
c = Checker()


def diff(*fields):  # (label, found, wanted) -> text naming only the wrong fields
    return ", ".join(f"{k}={g!r} (want {w!r})" for k, g, w in fields if g != w)


ns = "a18-shop"
svc = get("svc", "api", ns)
c.check("Service api exists", svc is not None, "not found")
c.check("api selector is app=api", jp(svc, "spec.selector") == {"app": "api"}, f"spec.selector={jp(svc,'spec.selector')} (want only app=api)", weight=2)
tp = jp(svc, "spec.ports.0.targetPort")
c.check("api targetPort is 80", tp == 80, f"spec.ports[0].targetPort={tp!r} (want 80)", weight=2)
d = get("deploy", "api", ns)
rp = jp(container(d), "readinessProbe") or {}
c.check("Deployment api keeps a readinessProbe on an existing path", bool(rp) and jp(rp, "httpGet.path") in ("/", "/index.html"), f"readinessProbe httpGet.path={jp(rp,'httpGet.path')!r} (want / or /index.html)" if rp else "no readinessProbe on Deployment api", weight=2)
ready = wait_until(lambda: deploy_ready(ns, "api"), 60)
c.check("Deployment api has 2/2 Ready pods", ready, "api Pods were not all updated and Ready within 60s", weight=2)


def eps(name):
    e = get("endpoints", name, ns)
    return [a["ip"] for s in (jp(e, "subsets", []) or []) for a in (s.get("addresses") or [])]


wait_until(lambda: len(eps("api")) == 2, 20)
c.check("Service api has 2 endpoints", len(eps("api")) == 2, f"Service api endpoints={eps('api')} (want 2)", weight=2)
ok, body = curl_from(ns, "client", "http://api", 3)
c.check("client can reach http://api", ok and "It works" in body, f"wget http://api from Pod client: succeeded={ok}, body={body[:60]!r} (want 'It works')")

out = read("out.txt") or ""
c.check("out.txt has the httpd page body", "It works" in out, f"out.txt={out[:60]!r} (want the page containing 'It works')")
c.check("fqdn.txt is api.a18-shop.svc.cluster.local", (read("fqdn.txt") or "").strip().rstrip(".") == "api.a18-shop.svc.cluster.local", f"fqdn.txt={(read('fqdn.txt') or '')[:80]!r} (want 'api.a18-shop.svc.cluster.local')")

np_ = get("svc", "api-np", ns)
c.check("api-np is a NodePort with nodePort 30280, port 80", jp(np_, "spec.type") == "NodePort" and jp(np_, "spec.ports.0.nodePort") == 30280 and jp(np_, "spec.ports.0.port") == 80,
        diff(("type", jp(np_, "spec.type"), "NodePort"), ("nodePort", jp(np_, "spec.ports.0.nodePort"), 30280), ("port", jp(np_, "spec.ports.0.port"), 80)), weight=2)
c.check("api-np targets the api pods (2 endpoints)", len(eps("api-np")) == 2, f"api-np endpoints={eps('api-np')} (want 2)", weight=2)
nodes = items("nodes")
ip = next((a["address"] for a in jp(nodes[0], "status.addresses", []) if a["type"] == "InternalIP"), None) if nodes else None
ok, body = curl(f"http://{ip}:30280") if ip else (False, "")
c.check("NodePort 30280 answers on a node", ok and "It works" in body, f"GET http://{ip}:30280 succeeded={ok}, body={body[:60]!r} (want 'It works')")

hl = get("svc", "api-hl", ns)
c.check("api-hl is headless (clusterIP None)", jp(hl, "spec.clusterIP") == "None", f"api-hl spec.clusterIP={jp(hl,'spec.clusterIP')!r} (want 'None')", weight=2)
c.check("api-hl selects the api pods (2 endpoints)", len(eps("api-hl")) == 2, f"api-hl endpoints={eps('api-hl')} (want 2)")
c.check("hl-count.txt is 2", (read("hl-count.txt") or "").strip() == "2", f"hl-count.txt={(read('hl-count.txt') or '')[:40]!r} (want '2')")
c.done()
