---
id: m04
title: Node-wide collector, pinned cache and co-located front end
topics: scheduling, resources, limitranges, daemonsets
domains: design-build, config-security
difficulty: hard
mixed: true
weight: 10
minutes: 13
namespaces: m04-nodes
cleanup:
source: https://kubernetes.io/docs/concepts/scheduling-eviction/assign-pod-node/
---
## Task
The cluster has three nodes (one control-plane, two workers). Exactly one worker node is already labelled `m04-role=cache`. Namespace `m04-nodes` contains a LimitRange named `defaults`. Create the following in Namespace `m04-nodes`:

1. DaemonSet `collector` (image `busybox:1.36`, command `sleep 3600`) that runs exactly one Ready Pod on **every** node, including the control-plane node.
2. Deployment `cache` with `2` replicas, image `nginx:1.27-alpine`, Pod label `app=cache`. Its Pods may only run on nodes labelled `m04-role=cache`. Its container must have Quality of Service class **Guaranteed**, with CPU request and limit both `100m` and memory request and limit both `64Mi`.
3. Deployment `front` with `2` replicas, image `nginx:1.27-alpine`, Pod label `app=front`. By a **required** Pod affinity rule (topology key `kubernetes.io/hostname`) every `front` Pod must run on a node that already runs a Pod labelled `app=cache`. Do not use `nodeName` or a `nodeSelector` for this.
4. Write the QoS class of one of the `cache` Pods (read from the cluster, not typed by hand) to `{{COURSE}}/qos.txt`.

Do not modify the LimitRange or any existing node label, and do not add other labels to nodes.

## Hints
- `k get nodes --show-labels`, `k -n m04-nodes get limitrange defaults -o yaml`
- The control-plane node carries the taint `node-role.kubernetes.io/control-plane:NoSchedule`; the DaemonSet needs a matching toleration.
- Guaranteed needs requests equal to limits for CPU **and** memory in every container. The LimitRange fills in a default request or limit only when you leave one out, so think about what happens if you set only limits.
- `k -n m04-nodes get pod -l app=cache -o jsonpath='{.items[0].status.qosClass}'`
- `podAffinity.requiredDuringSchedulingIgnoredDuringExecution` with a `labelSelector` and `topologyKey`.

## Solution
```yaml
apiVersion: apps/v1
kind: DaemonSet
metadata: {name: collector, namespace: m04-nodes}
spec:
  selector: {matchLabels: {app: collector}}
  template:
    metadata: {labels: {app: collector}}
    spec:
      tolerations:
      - {key: node-role.kubernetes.io/control-plane, operator: Exists, effect: NoSchedule}
      containers:
      - {name: c, image: "busybox:1.36", command: ["sleep", "3600"]}
---
apiVersion: apps/v1
kind: Deployment
metadata: {name: cache, namespace: m04-nodes}
spec:
  replicas: 2
  selector: {matchLabels: {app: cache}}
  template:
    metadata: {labels: {app: cache}}
    spec:
      nodeSelector: {m04-role: cache}
      containers:
      - name: c
        image: nginx:1.27-alpine
        resources:
          requests: {cpu: 100m, memory: 64Mi}
          limits: {cpu: 100m, memory: 64Mi}
---
apiVersion: apps/v1
kind: Deployment
metadata: {name: front, namespace: m04-nodes}
spec:
  replicas: 2
  selector: {matchLabels: {app: front}}
  template:
    metadata: {labels: {app: front}}
    spec:
      affinity:
        podAffinity:
          requiredDuringSchedulingIgnoredDuringExecution:
          - topologyKey: kubernetes.io/hostname
            labelSelector: {matchLabels: {app: cache}}
      containers:
      - {name: c, image: "nginx:1.27-alpine"}
```
```bash
k -n m04-nodes get pod -l app=cache -o jsonpath='{.items[0].status.qosClass}' > {{COURSE}}/qos.txt
```
