from kcheck import *
c = Checker()


def wrong(*rows, other=""):
    """Grader message from (field, found, wanted) rows, naming only the mismatches."""
    return ", ".join(f"{f}={g!r} (want {w!r})" for f, g, w in rows if g != w) or other

ns = "b14-egress"


def pod(app):
    ps = [p for p in pods_of(ns, f"app={app}") if jp(p, "status.phase") == "Running"]
    return ps[0]["metadata"]["name"] if ps else None


client, dbp, cachep = pod("client"), pod("db"), pod("cache")
intr = "intruder"

# ---- policy objects
ce = get("networkpolicy", "client-egress", ns)
di = get("networkpolicy", "db-ingress", ns)
c.check("NetworkPolicy client-egress selects app=client and is an Egress policy",
        ce is not None and jp(ce, "spec.podSelector.matchLabels.app") == "client" and "Egress" in (jp(ce, "spec.policyTypes", []) or []),
        "NetworkPolicy client-egress not found" if ce is None else wrong(("podSelector app", jp(ce, "spec.podSelector.matchLabels.app"), "client"), ("policyTypes has Egress", "Egress" in (jp(ce, "spec.policyTypes", []) or []), True)), weight=2)
rules = jp(ce, "spec.egress", []) or []


def ports_of(r):
    return {(p.get("protocol", "TCP"), str(p.get("port"))) for p in r.get("ports", []) or []}


db_ok = any(any(jp(t, "podSelector.matchLabels.app") == "db" for t in r.get("to", []) or []) and ("TCP", "80") in ports_of(r) for r in rules)
c.check("client-egress allows app=db on TCP 80", db_ok, f"no egress rule to app=db on TCP 80; rules (to app, ports)={[([jp(t, 'podSelector.matchLabels.app') for t in r.get('to', []) or []], sorted(ports_of(r))) for r in rules]}"[:220], weight=2)
dns_ok = False
for r in rules:
    for t in r.get("to", []) or []:
        if (jp(t, "namespaceSelector|matchLabels|kubernetes.io/metadata.name") == "kube-system"
                and jp(t, "podSelector|matchLabels|k8s-app") == "kube-dns"
                and {("UDP", "53"), ("TCP", "53")} <= ports_of(r)):
            dns_ok = True
c.check("DNS egress: ONE peer combining namespace kube-system AND pod k8s-app=kube-dns, UDP+TCP 53", dns_ok,
        f"need one 'to' peer with namespaceSelector AND podSelector, ports UDP+TCP 53; found {[(jp(t, 'namespaceSelector.matchLabels'), jp(t, 'podSelector.matchLabels'), sorted(ports_of(r))) for r in rules for t in (r.get('to') or [])]}"[:250], weight=3)
c.check("client-egress has no allow-all egress rule",
        all(r.get("to") and r.get("ports") for r in rules) and len(rules) >= 2, f"{len(rules)} egress rules (want at least 2); rules without 'to' or 'ports' (0-based)={[i for i, r in enumerate(rules) if not (r.get('to') and r.get('ports'))]}")
c.check("NetworkPolicy db-ingress selects app=db, allows ingress from app=client only",
        di is not None and jp(di, "spec.podSelector.matchLabels.app") == "db" and "Ingress" in (jp(di, "spec.policyTypes", []) or [])
        and [jp(f, "podSelector.matchLabels.app") for r in jp(di, "spec.ingress", []) or [] for f in r.get("from", []) or []] == ["client"],
        "NetworkPolicy db-ingress not found" if di is None else wrong(("podSelector app", jp(di, "spec.podSelector.matchLabels.app"), "db"), ("policyTypes has Ingress", "Ingress" in (jp(di, "spec.policyTypes", []) or []), True), ("from pod app labels", [jp(f, "podSelector.matchLabels.app") for r in jp(di, "spec.ingress", []) or [] for f in r.get("from", []) or []], ["client"])), weight=2)
fdocs = [d.get("metadata", {}).get("name") for d in yaml_docs("np.yaml") if d.get("kind") == "NetworkPolicy"]
c.check("np.yaml contains the client-egress policy", "client-egress" in fdocs, f"policies in file={fdocs}")

# ---- behaviour (kindnet needs a few seconds)
def allowed(frm, url):
    return curl_from(ns, frm, url, 3)[0] if frm else False


blocked_cache = wait_until(lambda: not allowed(client, "http://cache"), 30, 3) if client else False
ok_db = wait_until(lambda: allowed(client, "http://db"), 20, 3) if client else False
c.check("client reaches Service db by name (DNS + egress + ingress all work)", ok_db, "wget http://db failed from the client Pod" if client else "no Running Pod with app=client, so not tested", weight=3)
c.check("client cannot reach Service cache", blocked_cache, "client can still reach http://cache" if client else "no Running Pod with app=client, so not tested", weight=3)
rc, out = exec_(ns, client, ["nslookup", "db.b14-egress.svc.cluster.local"]) if client else (1, "")
c.check("DNS resolution works from client", rc == 0 and "Address" in out, f"nslookup db from client: rc={rc} {out.strip()[:100]!r}" if client else "no Running Pod with app=client, so not tested")
c.check("intruder cannot reach db", not allowed(intr, "http://db"), "intruder reached db", weight=2)
c.check("cache pod cannot reach db", not allowed(cachep, "http://db"), "cache reached db", weight=1)
c.done()
