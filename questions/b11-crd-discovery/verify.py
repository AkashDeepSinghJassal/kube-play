from kcheck import *
c = Checker()


def wrong(*rows, other=""):
    """Grader message from (field, found, wanted) rows, naming only the mismatches."""
    return ", ".join(f"{f}={g!r} (want {w!r})" for f, g, w in rows if g != w) or other

ns = "b11-crd"
W = "widgets.b11.example.com"

wcrd = get("crd", W)
gcrd = get("crd", "gadgets.b11.example.com")
c.check("CRDs still installed and unmodified (scope, enum)",
        jp(wcrd, "spec.scope") == "Namespaced" and jp(gcrd, "spec.scope") == "Cluster"
        and jp(wcrd, "spec.versions.0.schema.openAPIV3Schema.properties.spec.properties.size.enum") == ["small", "medium", "large"],
        "deleted or changed: " + wrong(("widgets scope", jp(wcrd, "spec.scope"), "Namespaced"), ("gadgets scope", jp(gcrd, "spec.scope"), "Cluster"), ("widgets size enum", jp(wcrd, "spec.versions.0.schema.openAPIV3Schema.properties.spec.properties.size.enum"), ["small", "medium", "large"])))

found = {}
for l in (read("found.txt") or "").splitlines():
    if ":" in l:
        a, b = l.split(":", 1)
        found[a.strip().lower()] = b.strip().lower()
c.check("found.txt: widgets namespaced, gadgets cluster", found == {"widgets": "namespaced", "gadgets": "cluster"},
        f"found.txt read as {found} (want widgets: namespaced, gadgets: cluster)"[:200], weight=2)

sizes = [l.strip() for l in (read("sizes.txt") or "").splitlines() if l.strip()]
c.check("sizes.txt lists the enum values small, medium, large (one per line)",
        sorted(sizes) == ["large", "medium", "small"], f"sizes.txt lines={sizes[:8]} (want small, medium, large, one per line)"[:200], weight=2)

w3 = get(W, "w3", ns)
c.check("Widget w3 exists with size large", jp(w3, "spec.size") == "large", "Widget w3 not found in b11-crd" if w3 is None else f"w3 spec.size={jp(w3,'spec.size')!r} (want 'large')", weight=2)
d = yaml_doc("w3.yaml", "Widget")
c.check("w3.yaml is a Widget manifest for w3 (size large)",
        d is not None and jp(d, "metadata.name") == "w3" and jp(d, "spec.size") == "large", "w3.yaml missing, invalid or not a Widget" if d is None else wrong(("metadata.name", jp(d, "metadata.name"), "w3"), ("spec.size", jp(d, "spec.size"), "large")))
c.check("Widget w1 patched to size small", jp(get(W, "w1", ns), "spec.size") == "small",
        f"w1 spec.size={jp(get(W,'w1',ns),'spec.size')!r} (want 'small')", weight=2)
c.check("Widget w2 deleted", get(W, "w2", ns) is None and get(W, "w1", ns) is not None, "w2 still exists (or w1 gone)")
c.check("Gadget b11-g1 untouched", get("gadgets.b11.example.com", "b11-g1") is not None, "Gadget b11-g1 not found (it must not be deleted)")

lst = read("list.txt") or ""
lines = [l.split() for l in lst.splitlines() if l.strip()]
hdr = [x.upper() for x in lines[0]] if lines else []
names = [l[0] for l in lines[1:]]
c.check("list.txt shows the Widgets with a SIZE column (w1 small, w3 large, no w2)",
        "SIZE" in hdr and sorted(names) == ["w1", "w3"] and "small" in lst and "large" in lst,
        "list.txt missing or empty" if not lines else f"header={hdr}, names={names}, sizes shown={[s for s in ('small', 'large') if s in lst]} (want a SIZE column, w1 small, w3 large, no w2)"[:200], weight=2)
c.done()
