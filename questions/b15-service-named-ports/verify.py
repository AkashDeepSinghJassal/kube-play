import re
from kcheck import *
c = Checker()


def wrong(*rows, other=""):
    """Grader message from (field, found, wanted) rows, naming only the mismatches."""
    return ", ".join(f"{f}={g!r} (want {w!r})" for f, g, w in rows if g != w) or other

ns = "b15-svc"


def port0(s):
    return (jp(s, "spec.ports", []) or [{}])[0]


s = get("svc", "shop", ns)
c.check("Service shop: ClusterIP, port 8080, targetPort web",
        s is not None and jp(s, "spec.type") == "ClusterIP" and port0(s).get("port") == 8080 and port0(s).get("targetPort") == "web",
        "Service shop not found" if s is None else wrong(("type", jp(s,'spec.type'), "ClusterIP"), ("port", port0(s).get('port'), 8080), ("targetPort", port0(s).get('targetPort'), "web")), weight=2)
c.check("Service shop: sessionAffinity ClientIP", jp(s, "spec.sessionAffinity") == "ClientIP",
        f"sessionAffinity={jp(s,'spec.sessionAffinity')!r} (want 'ClientIP')")

n = get("svc", "shop-np", ns)
c.check("Service shop-np: NodePort 30331, targetPort web",
        n is not None and jp(n, "spec.type") == "NodePort" and port0(n).get("nodePort") == 30331 and port0(n).get("targetPort") == "web",
        "Service shop-np not found" if n is None else wrong(("type", jp(n,'spec.type'), "NodePort"), ("nodePort", port0(n).get('nodePort'), 30331), ("targetPort", port0(n).get('targetPort'), "web")), weight=2)

h = get("svc", "shop-hl", ns)
c.check("Service shop-hl is headless (clusterIP None) selecting the shop Pods",
        h is not None and jp(h, "spec.clusterIP") == "None" and (jp(h, "spec.selector", {}) or {}).get("app") == "shop",
        "Service shop-hl not found" if h is None else wrong(("clusterIP", jp(h,'spec.clusterIP'), "None"), ("selector app", (jp(h,'spec.selector',{}) or {}).get("app"), "shop")))

l = get("svc", "legacy", ns)
c.check("Service legacy: ExternalName shop.b15-svc.svc.cluster.local",
        l is not None and jp(l, "spec.type") == "ExternalName" and jp(l, "spec.externalName") == "shop.b15-svc.svc.cluster.local",
        "Service legacy not found" if l is None else wrong(("type", jp(l,'spec.type'), "ExternalName"), ("externalName", jp(l,'spec.externalName'), "shop.b15-svc.svc.cluster.local")))


def body_ok(url):
    ok, out = curl(url)
    return ok and "Welcome to nginx" in out


c.check("shop:8080 serves the nginx page (named targetPort resolves)",
        wait_until(lambda: body_ok(f"http://shop.{ns}:8080"), 30), "curl http://shop.b15-svc:8080 did not return the nginx page within 30s", weight=2)
c.check("legacy:8080 resolves through the ExternalName to shop",
        wait_until(lambda: body_ok(f"http://legacy.{ns}:8080"), 30), "curl http://legacy.b15-svc:8080 did not return the nginx page within 30s")

nodes = [jp([a for a in jp(x, "status.addresses", []) if a.get("type") == "InternalIP"], "0.address") for x in items("nodes")]
nodes = [x for x in nodes if x]
bad = [ip for ip in nodes if not wait_until(lambda ip=ip: body_ok(f"http://{ip}:30331"), 20)]
c.check("NodePort 30331 answers on every node InternalIP", bool(nodes) and not bad, f"NodePort 30331 did not return the nginx page on node IPs {bad}" if nodes else "no node InternalIP could be read", weight=2)


def hl_ips():
    ok, out = exec_(PROBE_NS, PROBE_POD, ["nslookup", f"shop-hl.{ns}.svc.cluster.local"])
    ips = set(re.findall(r"Address(?: \d+)?:\s*(\d+\.\d+\.\d+\.\d+)", out.split("Name:", 1)[1])) if "Name:" in out else set()
    return ips if len(ips) >= 3 else None


ensure_probe()
c.check("headless shop-hl DNS returns the 3 Pod A records", bool(wait_until(hl_ips, 20)), "nslookup returned fewer than 3 addresses")

slices = items("endpointslices", ns, "kubernetes.io/service-name=shop")
live = sum(1 for sl in slices for e in sl.get("endpoints", []) or [] if (e.get("conditions") or {}).get("ready", True))
txt = (read("eps.txt") or "").strip()
c.check("eps.txt holds the endpoint count of Service shop", live == 3 and txt == str(live), f"eps.txt={txt[:40]!r}, live ready endpoints of Service shop={live} (want 3 endpoints and that number in the file)")
c.done()
