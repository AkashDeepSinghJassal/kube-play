from kcheck import *
c = Checker()


def diff(*fields):  # (label, found, wanted) -> text naming only the wrong fields
    return ", ".join(f"{k}={g!r} (want {w!r})" for k, g, w in fields if g != w)
def anti_terms(terms):
    found = [f"topologyKey={t.get('topologyKey')} selector={jp(t, 'labelSelector.matchLabels') or jp(t, 'labelSelector.matchExpressions')}" for t in terms]
    return "; ".join(found)[:100] or "no required podAntiAffinity terms"


ns = "a04-sched"
nodes = items("nodes")
all_names = sorted(n["metadata"]["name"] for n in nodes)
cp = [n["metadata"]["name"] for n in nodes if "node-role.kubernetes.io/control-plane" in n["metadata"].get("labels", {})]
ssd = [n["metadata"]["name"] for n in nodes if n["metadata"].get("labels", {}).get("disk") == "ssd"]

ds = get("ds", "node-agent", ns)
c.check("DaemonSet node-agent still exists (image busybox:1.36)", ds is not None and jp(container(ds), "image") == "busybox:1.36", "DaemonSet node-agent not found" if ds is None else f"image={jp(container(ds),'image')!r} (want 'busybox:1.36')")
def agent_nodes():
    ps = [p for p in pods_of(ns, "app=node-agent") if is_ready(p)]
    s = sorted(p["spec"].get("nodeName", "") for p in ps)
    return s if s == all_names else None
placed = wait_until(agent_nodes, 60)
c.check("node-agent has a Ready Pod on every node", bool(placed),
        f"ready agent on: {sorted(p['spec'].get('nodeName','') for p in pods_of(ns,'app=node-agent') if is_ready(p))}; want one on each of {all_names}", weight=3)
c.check("a control-plane node runs an agent Pod", bool(placed) and all(n in placed for n in cp), f"no confirmed agent on control-plane {cp}" if placed else f"not every node has a Ready agent, so control-plane {cp} was not confirmed")

c.check("exactly one node labelled disk=ssd", len(ssd) == 1, f"nodes labelled disk=ssd: {ssd} (want exactly one)", weight=2)
c.check("the ssd node is a worker, not the control-plane", len(ssd) == 1 and ssd[0] not in cp, f"nodes labelled disk=ssd: {ssd}, control-plane: {cp} (want exactly one worker)")

d = get("deploy", "pinned", ns)
c.check("Deployment pinned: 2 replicas, nginx:1.27-alpine, label app=pinned",
        d is not None and jp(d, "spec.replicas") == 2 and jp(container(d), "image") == "nginx:1.27-alpine"
        and jp(d, "spec.template.metadata.labels.app") == "pinned", "Deployment pinned not found" if d is None else diff(("replicas", jp(d, "spec.replicas"), 2),
             ("image", jp(container(d), "image"), "nginx:1.27-alpine"),
             ("template label app", jp(d, "spec.template.metadata.labels.app"), "pinned")))
wait_until(lambda: deploy_ready(ns, "pinned"), 60)
pp = pods_of(ns, "app=pinned")
pn = {p["spec"].get("nodeName") for p in pp if is_ready(p)}
c.check("pinned: 2 Ready Pods, all on the disk=ssd node", len(pp) == 2 and len(ssd) == 1 and pn == set(ssd), f"{len(pp)} app=pinned Pods (want 2), Ready ones on {sorted(map(str, pn))}; disk=ssd nodes: {ssd}", weight=2)
sp = pod_spec(d)
sel = bool(jp(sp, "nodeSelector.disk") == "ssd" or "disk" in str(jp(sp, "affinity.nodeAffinity", {})))
c.check("pinned uses nodeSelector/nodeAffinity on disk (not hard-coded nodeName)", sel and not sp.get("nodeName"), f"nodeName={sp.get('nodeName')!r} is hard-coded (remove it)" if sp.get("nodeName") else f"no nodeSelector/nodeAffinity on label disk; nodeSelector={jp(sp,'nodeSelector')}")

a = get("pod", "affine", ns)
c.check("Pod affine exists with image nginx:1.27-alpine and label app=affine",
        a is not None and jp(container(a), "image") == "nginx:1.27-alpine" and jp(a, "metadata.labels.app") == "affine", "Pod affine not found" if a is None else diff(("image", jp(container(a), "image"), "nginx:1.27-alpine"),
             ("label app", jp(a, "metadata.labels.app"), "affine")))
terms = jp(a, "spec.affinity.podAntiAffinity.requiredDuringSchedulingIgnoredDuringExecution", []) or []
good = any(t.get("topologyKey") == "kubernetes.io/hostname" and "pinned" in str(t.get("labelSelector")) for t in terms)
c.check("affine has required podAntiAffinity against app=pinned on kubernetes.io/hostname", good, f"want topologyKey=kubernetes.io/hostname selecting app=pinned; found: {anti_terms(terms)}", weight=2)
ok = wait_until(lambda: is_ready(get("pod", "affine", ns)), 30)
node = jp(get("pod", "affine", ns), "spec.nodeName")
c.check("affine is Running on a node without pinned Pods", ok and node not in pn, f"affine Ready={bool(ok)}, on node {node}; pinned Pods are on {sorted(map(str, pn))}", weight=2)
c.done()
