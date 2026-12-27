from kcheck import *

c = Checker()
north, south = "q07-harbour", "q07-depot"


def alive(ns):
    return {jp(p, "metadata.name"): p for p in items("pods", ns) if not jp(p, "metadata.deletionTimestamp")}


def route(p):
    return next((e.get("value") for e in jp(container(p), "env", []) or [] if e["name"] == "ROUTE"), None)


n, s = alive(north), alive(south)
kept = [p for p in n.values() if route(p) == "baltic"]
dupes = [name for name, p in s.items() if route(p) == "baltic"]
one_left = len(kept) + len(dupes) == 1
progress = "courier-6" not in n or "courier-3" not in s
c.check("only the baltic Pod in the north Namespace is left", one_left and len(kept) == 1 and is_ready(kept[0]),
        f"baltic Pods: {len(kept)} in {north}, {len(dupes)} in {south}", weight=3)
note = jp(kept[0], "metadata.annotations", {}).get("checked-by") if kept else None
c.check("the remaining Pod has the annotation", note == "dispatch",
        f"checked-by={note!r} on the baltic Pod in the north Namespace" if kept else "no baltic Pod in the north Namespace", weight=2)
others_n = sorted(x for x, p in n.items() if route(p) != "baltic")
others_s = sorted(x for x, p in s.items() if route(p) != "baltic")
marked = [x for pods in (n, s) for x, p in pods.items() if route(p) != "baltic" and "checked-by" in jp(p, "metadata.annotations", {})]
same = others_s == ["courier-1", "courier-2", "courier-4"] and others_n == ["courier-5", "courier-7"] and not marked
c.check("the other Pods are untouched", progress and same,
        f"other Pods: {south}={others_s}, {north}={others_n}, annotated={marked}" if progress else "checked once one of the baltic Pods is deleted")
c.done()
