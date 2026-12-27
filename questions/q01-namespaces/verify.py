from kcheck import *

c = Checker()
want = {n["metadata"]["name"] for n in items("ns", selector="owner=finance,tier=live")}
lines = [l.strip() for l in (read("finance-live") or "").splitlines() if l.strip()]
c.check("finance-live lists exactly the live finance Namespaces", bool(want) and set(l.split("/")[-1] for l in lines) == want,
        f"expected {sorted(want)}, got {lines[:6]}" if lines else "finance-live is missing or empty", weight=2)
bad = [l for l in lines if " " in l or "/" in l or l == "NAME"]
c.check("only bare names, one per line", bool(lines) and not bad, f"bad lines: {bad[:3]}" if lines else "finance-live is missing or empty")
tab = (read("owners.txt") or "").splitlines()
head = tab[0].split() if tab else []
c.check("owners.txt is a table with an OWNER column", {"NAME", "STATUS", "OWNER"} <= set(head),
        f"columns={head}" if tab else "owners.txt is missing or empty", weight=2)
at = tab[0].find("OWNER") if tab else -1
rows = {l.split()[0]: (l[at:].split() or [""])[0] for l in tab[1:] if l.split()} if at >= 0 else {}
wantrows = {"q01-cart": "shop", "q01-fraud": "finance", "q01-invoice": "finance", "q01-maps": "travel", "q01-tax": "finance"}
off = [n for n, o in wantrows.items() if rows.get(n) != o]
c.check("owners.txt covers all Namespaces", not off and "default" in rows, f"missing or without owner: {off or ['default']}")
c.done()
