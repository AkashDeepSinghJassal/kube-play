---
id: a04
title: DaemonSet on every node, node labels and pod affinity
topics: scheduling, pods, troubleshooting
difficulty: medium
weight: 6
minutes: 8
namespaces: a04-sched
source: https://kubernetes.io/docs/concepts/scheduling-eviction/assign-pod-node/
---
## Task
Namespace `a04-sched` contains a DaemonSet `node-agent`. The cluster has three nodes (one control-plane, two workers), but the agent only runs on the workers. Do all of the following:

1. Fix DaemonSet `node-agent` so that it runs one Pod on **every** node, including the control-plane node. Do not delete and recreate it with a different image or name.
2. Label **exactly one worker** node with `disk=ssd` (any worker; the control-plane node must not get the label).
3. Create a Deployment `pinned` in `a04-sched` with **2** replicas, image `nginx:1.27-alpine`, Pod label `app=pinned`. Its Pods may only be scheduled on nodes labelled `disk=ssd`.
4. Create a Pod `affine` in `a04-sched` (image `nginx:1.27-alpine`, label `app=affine`) that, by a **required** rule, must never run on the same node (topology key `kubernetes.io/hostname`) as any Pod with label `app=pinned`. It must end up `Running`.

## Hints
- `k -n a04-sched describe ds node-agent` and `k get nodes -o wide`; look at the node's `Taints`.
- The control-plane taint is `node-role.kubernetes.io/control-plane:NoSchedule`; a DaemonSet needs a matching toleration in its Pod template.
- `k label node <name> disk=ssd`
- `nodeSelector` (or `nodeAffinity`) for the Deployment; `podAntiAffinity.requiredDuringSchedulingIgnoredDuringExecution` with a `labelSelector` and `topologyKey` for the Pod.

## Solution
```bash
k get nodes
k describe node ckad-control-plane | grep Taints
k -n a04-sched patch ds node-agent --type=json -p '[{"op":"add","path":"/spec/template/spec/tolerations","value":[{"key":"node-role.kubernetes.io/control-plane","operator":"Exists","effect":"NoSchedule"}]}]'
k label node ckad-worker disk=ssd
```
```yaml
apiVersion: apps/v1
kind: Deployment
metadata: {name: pinned, namespace: a04-sched}
spec:
  replicas: 2
  selector: {matchLabels: {app: pinned}}
  template:
    metadata: {labels: {app: pinned}}
    spec:
      nodeSelector: {disk: ssd}
      containers:
      - {name: nginx, image: "nginx:1.27-alpine"}
---
apiVersion: v1
kind: Pod
metadata: {name: affine, namespace: a04-sched, labels: {app: affine}}
spec:
  affinity:
    podAntiAffinity:
      requiredDuringSchedulingIgnoredDuringExecution:
      - topologyKey: kubernetes.io/hostname
        labelSelector: {matchLabels: {app: pinned}}
  containers:
  - {name: nginx, image: "nginx:1.27-alpine"}
```
